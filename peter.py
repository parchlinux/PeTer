#!/usr/bin/env python3
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("Vte", "3.91")

from gi.repository import Gtk, Vte, GLib, Gdk, Adw, Pango
import os
import json


class Settings:
    def __init__(self):
        self.config_dir = os.path.expanduser("~/.config/peter-terminal")
        self.config_file = os.path.join(self.config_dir, "settings.json")
        self.default_settings = {
            "shell": os.environ.get('SHELL', '/bin/bash'),
            "font_family": "monospace",
            "font_size": 12
        }
        self.settings = self.load_settings()

    def load_settings(self):
        try:
            os.makedirs(self.config_dir, exist_ok=True)
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r') as f:
                    return {**self.default_settings, **json.load(f)}
        except Exception as e:
            print(f"Error loading settings: {e}")
        return self.default_settings.copy()

    def save_settings(self):
        try:
            os.makedirs(self.config_dir, exist_ok=True)
            with open(self.config_file, 'w') as f:
                json.dump(self.settings, f, indent=2)
        except Exception as e:
            print(f"Error saving settings: {e}")

    def get(self, key):
        return self.settings.get(key, self.default_settings.get(key))

    def set(self, key, value):
        self.settings[key] = value
        self.save_settings()


class TerminalTab(Gtk.Box):
    def __init__(self, window, settings):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.window = window
        self.settings = settings

        
        self.terminal = Vte.Terminal()
        self.terminal.set_scroll_on_output(True)
        self.terminal.set_scroll_on_keystroke(True)
        
        
        self.terminal.set_hexpand(True)
        self.terminal.set_vexpand(True)
        
        
        self.apply_terminal_styling()
        
        
        self.terminal.connect("notify::font-scale", self.on_terminal_changed)

        
        self.append(self.terminal)

        
        self.spawn_shell()

    def apply_terminal_styling(self):
        
        from gi.repository import Pango
        font_desc = f"{self.settings.get('font_family')} {self.settings.get('font_size')}"
        pango_font_desc = Pango.FontDescription.from_string(font_desc)
        self.terminal.set_font(pango_font_desc)
        
        
        GLib.timeout_add(100, self.update_window_background)

    def on_terminal_changed(self, *args):
        
        self.apply_terminal_styling()

    def update_window_background(self):
        
        try:
            bg_color = self.terminal.get_color_background_for_draw()
            if bg_color and self.window:
                self.window.apply_terminal_background(bg_color)
        except:
            pass
        return False 

    def spawn_shell(self):
        
        try:
            shell_command = self.settings.get('shell')
            
            
            env = os.environ.copy()
            env['TERM'] = 'xterm-256color'
            env['TERMINAL_EMULATOR'] = 'PeTer'
            env['TERM_PROGRAM'] = 'PeTer'
            env['TERM_PROGRAM_VERSION'] = '1.0'
            
            
            
            env_list = [f"{k}={v}" for k, v in env.items()]
            
            success = self.terminal.spawn_sync(
                Vte.PtyFlags.DEFAULT,
                os.environ.get('HOME'),  
                [shell_command],         
                env_list,                
                GLib.SpawnFlags.DEFAULT,
                None, None,              
                None                     
            )
            if not success:
                print(f"Failed to spawn shell: {shell_command}")
        except Exception as e:
            print(f"Error spawning shell: {e}")


class SettingsDialog(Adw.PreferencesWindow):
    def __init__(self, parent, settings):
        super().__init__(transient_for=parent, modal=True)
        self.set_title("PeTer Settings")
        self.settings = settings
        
        
        page = Adw.PreferencesPage()
        page.set_title("General")
        page.set_icon_name("preferences-system-symbolic")
        
        
        terminal_group = Adw.PreferencesGroup()
        terminal_group.set_title("Terminal")
        terminal_group.set_description("Configure terminal behavior")
        
        
        self.shell_row = Adw.EntryRow()
        self.shell_row.set_title("Shell Command")
        self.shell_row.set_text(settings.get('shell'))
        self.shell_row.connect("changed", self.on_shell_changed)
        terminal_group.add(self.shell_row)
        
        
        self.font_family_row = Adw.EntryRow()
        self.font_family_row.set_title("Font Family")
        self.font_family_row.set_text(settings.get('font_family'))
        self.font_family_row.connect("changed", self.on_font_family_changed)
        terminal_group.add(self.font_family_row)
        

        self.font_size_row = Adw.SpinRow.new_with_range(8, 24, 1)
        self.font_size_row.set_title("Font Size")
        self.font_size_row.set_value(settings.get('font_size'))
        self.font_size_row.connect("changed", self.on_font_size_changed)
        terminal_group.add(self.font_size_row)
        
        page.add(terminal_group)
        self.add(page)

    def on_shell_changed(self, entry):
        self.settings.set('shell', entry.get_text())

    def on_font_family_changed(self, entry):
        self.settings.set('font_family', entry.get_text())

    def on_font_size_changed(self, spin):
        self.settings.set('font_size', int(spin.get_value()))


class PeTerWindow(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app)
        self.set_title("PeTer")
        self.set_default_size(800, 600)
        
        
        self.settings = Settings()

        
        self.toolbar_view = Adw.ToolbarView()

        
        header_bar = Adw.HeaderBar()
        
        
        new_tab_button = Gtk.Button()
        new_tab_button.set_icon_name("tab-new-symbolic")
        new_tab_button.set_tooltip_text("New Terminal Tab")
        new_tab_button.connect("clicked", self.add_terminal_tab)
        header_bar.pack_start(new_tab_button)

        
        settings_button = Gtk.Button()
        settings_button.set_icon_name("preferences-system-symbolic")
        settings_button.set_tooltip_text("Settings")
        settings_button.connect("clicked", self.show_settings)
        header_bar.pack_start(settings_button)

        

        
        self.toolbar_view.add_top_bar(header_bar)

        
        self.tab_view = Adw.TabView()
        
        
        tab_bar = Adw.TabBar(view=self.tab_view)
        tab_bar.set_autohide(False)

        
        content_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        content_box.append(tab_bar)
        content_box.append(self.tab_view)

        
        self.toolbar_view.set_content(content_box)

        
        self.set_content(self.toolbar_view)

        
        self.tab_view.connect("close-page", self.on_tab_close)

        
        self.connect("notify::default-width", self.on_window_resize)
        self.connect("notify::default-height", self.on_window_resize)

        
        self.add_terminal_tab()


        self.connect("notify::fullscreened", self.on_fullscreen_changed)

    def apply_terminal_background(self, bg_color):

        try:
            css_provider = Gtk.CssProvider()
            rgba = f"rgba({int(bg_color.red * 255)}, {int(bg_color.green * 255)}, {int(bg_color.blue * 255)}, {bg_color.alpha})"
            css = f"""
            window {{
                background-color: {rgba};
            }}
            .terminal-background {{
                background-color: {rgba};
            }}
            headerbar {{
                background-color: transparent;
                background-image: none;
                box-shadow: none;
            }}
            tabbar {{
                background-color: transparent;
            }}
            """
            css_provider.load_from_string(css)
            
            display = Gdk.Display.get_default()
            Gtk.StyleContext.add_provider_for_display(
                display, css_provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
            )
        except Exception as e:
            print(f"Error applying background: {e}")

    def on_window_resize(self, *args):
        for i in range(self.tab_view.get_n_pages()):
            page = self.tab_view.get_nth_page(i)
            terminal_tab = page.get_child()
            if hasattr(terminal_tab, 'terminal'): 
                terminal_tab.terminal.queue_resize()

    def show_settings(self, *_):
        settings_dialog = SettingsDialog(self, self.settings)
        settings_dialog.present()

    def add_terminal_tab(self, *_):
        terminal_tab = TerminalTab(self, self.settings)
        page = self.tab_view.append(terminal_tab)
        page.set_title(f"PeTer - {self.tab_view.get_n_pages()}")
        self.tab_view.set_selected_page(page)

    def on_tab_close(self, tab_view, page):
        
        if self.tab_view.get_n_pages() <= 1:
            self.close()
        return False  

    def toggle_fullscreen(self, *_):
        if self.is_fullscreen():
            self.unfullscreen()
        else:
            self.fullscreen()

    def on_fullscreen_changed(self, *_):
        if hasattr(self, 'fullscreen_button'):
            if self.is_fullscreen():
                self.fullscreen_button.set_icon_name("view-restore-symbolic")
                self.fullscreen_button.set_tooltip_text("Exit Fullscreen")
            else:
                self.fullscreen_button.set_icon_name("view-fullscreen-symbolic")
                self.fullscreen_button.set_tooltip_text("Toggle Fullscreen")

    def minimize_window(self, *_):
        self.minimize()


class PeTer(Adw.Application):
    def __init__(self):
        super().__init__(application_id="com.parchlinux.PeTer")

    def do_activate(self):
        style_manager = Adw.StyleManager.get_default()
        style_manager.set_color_scheme(Adw.ColorScheme.PREFER_DARK)

        win = PeTerWindow(self)
        win.present()


if __name__ == "__main__":
    app = PeTer()
    app.run()