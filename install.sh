#!/bin/bash

set -e

REPO_URL="https://git.parchlinux.com/codewizaard/PeTer.git"
APP_NAME="peter"
INSTALL_DIR="/usr/local/bin"
DESKTOP_DIR="/usr/share/applications"
ICON_DIR="/usr/share/icons/hicolor"
TEMP_DIR="/tmp/peter-install"

echo "========================================="
echo "   PeTer Terminal Installer"
echo "========================================="

check_dependencies() {
    echo "Checking dependencies..."
    
    local missing_deps=()
    
    command -v git >/dev/null 2>&1 || missing_deps+=("git")
    command -v python3 >/dev/null 2>&1 || missing_deps+=("python3")
    command -v pip >/dev/null 2>&1 || missing_deps+=("python-pip")
    
    python3 -c "import gi" 2>/dev/null || missing_deps+=("python-gobject")
    
    if [ ${#missing_deps[@]} -ne 0 ]; then
        echo "Missing dependencies: ${missing_deps[*]}"
        echo "Please install them first:"
        echo "  Arch Linux: sudo pacman -S ${missing_deps[*]//python-pip/python-pip} ${missing_deps[*]//python-gobject/python-gobject}"
        echo "  Ubuntu/Debian: sudo apt install ${missing_deps[*]//python-gobject/python3-gi}"
        echo "  Fedora: sudo dnf install ${missing_deps[*]//python-gobject/python3-gobject}"
        exit 1
    fi
    
    echo "All dependencies satisfied!"
}

install_python_deps() {
    echo "Installing Python dependencies..."
    pip install --user pyinstaller
    
    echo "Installing PyGObject requirements..."
    python3 -c "
import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
gi.require_version('Vte', '3.91')
from gi.repository import Gtk, Adw, Vte
print('PyGObject dependencies OK')
" || {
        echo "PyGObject dependencies missing. Install them with:"
        echo "  Arch: sudo pacman -S gtk4 libadwaita vte4"
        echo "  Ubuntu: sudo apt install libgtk-4-dev libadwaita-1-dev libvte-2.91-dev"
        exit 1
    }
}

clone_and_build() {
    echo "Cloning repository..."
    rm -rf "$TEMP_DIR"
    git clone "$REPO_URL" "$TEMP_DIR"
    cd "$TEMP_DIR"
    
    echo "Building with PyInstaller..."
    pyinstaller --onefile --windowed --name peter peter.py
    
    if [ ! -f "dist/peter" ]; then
        echo "Build failed! Binary not found."
        exit 1
    fi
    
    echo "Build successful!"
}

install_system() {
    echo "Installing system-wide..."
    
    sudo cp "dist/peter" "$INSTALL_DIR/peter"
    sudo chmod +x "$INSTALL_DIR/peter"
    echo "Binary installed to $INSTALL_DIR/peter"
    
    echo "Creating desktop entry..."
    sudo tee "$DESKTOP_DIR/peter.desktop" > /dev/null << EOF
[Desktop Entry]
Name=PeTer Terminal
Comment=Modern Terminal Emulator
Exec=$INSTALL_DIR/peter
Icon=peter
Terminal=false
Type=Application
Categories=System;TerminalEmulator;
StartupNotify=true
StartupWMClass=peter
Keywords=terminal;shell;command;
EOF
    
    echo "Installing icon..."
    if [ -f "assets/peter.png" ]; then
        sudo cp "assets/peter.png" "$ICON_DIR/scalable/apps/peter.png"
    else
        echo "No icon found, using default terminal icon..."
        sudo ln -sf "$ICON_DIR/scalable/apps/utilities-terminal.svg" "$ICON_DIR/scalable/apps/peter.png" 2>/dev/null || \
        sudo ln -sf "/usr/share/pixmaps/terminal.png" "$ICON_DIR/48x48/apps/peter.png" 2>/dev/null || \
        echo "Warning: Could not set up icon"
    fi
    
    echo "Updating system databases..."
    sudo update-desktop-database "$DESKTOP_DIR" 2>/dev/null || true
    sudo gtk-update-icon-cache "$ICON_DIR" 2>/dev/null || true
}

cleanup() {
    echo "Cleaning up..."
    rm -rf "$TEMP_DIR"
}

uninstall() {
    echo "Uninstalling PeTer Terminal..."
    sudo rm -f "$INSTALL_DIR/peter"
    sudo rm -f "$DESKTOP_DIR/peter.desktop"
    sudo rm -f "$ICON_DIR/scalable/apps/peter.png"
    sudo rm -f "$ICON_DIR/48x48/apps/peter.png"
    sudo update-desktop-database "$DESKTOP_DIR" 2>/dev/null || true
    sudo gtk-update-icon-cache "$ICON_DIR" 2>/dev/null || true
    echo "PeTer Terminal uninstalled!"
}

show_help() {
    echo "Usage: $0 [OPTION]"
    echo ""
    echo "Options:"
    echo "  install    Install PeTer Terminal (default)"
    echo "  uninstall  Remove PeTer Terminal"
    echo "  --help     Show this help message"
    echo ""
    echo "Repository: $REPO_URL"
}

main() {
    case "${1:-install}" in
        "install")
            check_dependencies
            install_python_deps
            clone_and_build
            install_system
            cleanup
            echo ""
            echo "========================================="
            echo "   Installation Complete!"
            echo "========================================="
            echo "PeTer Terminal is now installed!"
            echo "Launch from applications menu or run: peter"
            ;;
        "uninstall")
            uninstall
            ;;
        "--help"|"-h"|"help")
            show_help
            ;;
        *)
            echo "Unknown option: $1"
            show_help
            exit 1
            ;;
    esac
}

if [ "$EUID" -eq 0 ]; then
    echo "Please don't run this script as root!"
    echo "It will ask for sudo when needed."
    exit 1
fi

main "$@"