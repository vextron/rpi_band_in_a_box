#!/usr/bin/env python3

import subprocess
import sys
import os
from pathlib import Path


def run_command(command, description):
    """Run a shell command and handle errors"""
    print(f"Running: {description}")
    try:
        result = subprocess.run(command, shell=True, check=True, 
                              capture_output=True, text=True)
        return True
    except subprocess.CalledProcessError as e:
        print(f"Error: {e}")
        print(f"Output: {e.output}")
        return False


def configure_spi_sd_card():
    """Configure SPI SD card module support"""
    print("Configuring SPI SD card support...")
    
    # Add device tree overlay for SPI SD card
    config_additions = [
        "# SPI SD Card Module Configuration",
        "dtoverlay=spi1-1cs",
        "dtparam=spi=on",
        ""
    ]
    
    try:
        # Read current config
        config_path = "/boot/config.txt"
        with open(config_path, 'r') as f:
            current_config = f.read()
            
        # Check if already configured
        if "SPI SD Card Module Configuration" in current_config:
            print("SPI SD card already configured")
            return True
            
        # Backup original config
        run_command(f"sudo cp {config_path} {config_path}.backup", 
                   "Backing up boot config")
        
        # Add our configuration
        with open("/tmp/config_addition.txt", 'w') as f:
            f.write('\n' + '\n'.join(config_additions))
            
        run_command(f"sudo sh -c 'cat /tmp/config_addition.txt >> {config_path}'",
                   "Adding SPI SD card configuration")
        
        print("SPI SD card configuration added")
        print("Reboot required for changes to take effect")
        return True
        
    except Exception as e:
        print(f"Error configuring SPI SD card: {e}")
        return False


def setup_raspberry_pi():
    """Setup Raspberry Pi for band-in-a-box"""
    print("Setting up Raspberry Pi Band-in-a-Box...")
    
    # Update system
    if not run_command("sudo apt update && sudo apt upgrade -y", 
                      "Updating system packages"):
        return False
    
    # Install required system packages
    packages = [
        "python3-pip",
        "python3-dev",
        "python3-setuptools",
        "python3-wheel",
        "libfreetype6-dev",
        "libjpeg-dev",
        "libopenjp2-7",
        "libtiff5",
        "i2c-tools",
        "python3-smbus",
        "python3-pil",
        "python3-numpy"
    ]
    
    package_list = " ".join(packages)
    if not run_command(f"sudo apt install -y {package_list}", 
                      "Installing system packages"):
        return False
    
    # Enable I2C and SPI
    if not run_command("sudo raspi-config nonint do_i2c 0", "Enabling I2C"):
        print("Warning: Could not enable I2C")
    
    if not run_command("sudo raspi-config nonint do_spi 0", "Enabling SPI"):
        print("Warning: Could not enable SPI")
        
    # Configure SPI SD card support
    if not configure_spi_sd_card():
        print("Warning: Could not configure SPI SD card support")
    
    # Enable UART for MIDI output
    if not run_command("sudo raspi-config nonint do_serial 0", "Enabling UART"):
        print("Warning: Could not enable UART")
    
    # Install Python dependencies
    if not run_command("pip3 install -r requirements.txt", 
                      "Installing Python dependencies"):
        return False
    
    # Create directories
    Path("setlists").mkdir(exist_ok=True)
    Path("midi").mkdir(exist_ok=True)
    
    print("\nSetup complete!")
    print("\nNext steps:")
    print("1. Place your MIDI files in the 'midi' directory")
    print("2. Create setlist JSON files in the 'setlists' directory")
    print("3. Connect your display to the I2C bus")
    print("4. Connect MIDI output circuit to GPIO 14 (UART TX)")
    print("5. Connect buttons to GPIO pins:")
    print("   - Play/Pause: GPIO 18")
    print("   - Stop: GPIO 19") 
    print("   - Next: GPIO 20")
    print("   - Previous: GPIO 21")
    print("   - Select/Menu: GPIO 16")
    print("6. Run: python3 main.py")
    
    return True


def create_systemd_service():
    """Create a systemd service for auto-start"""
    service_content = f"""[Unit]
Description=Band in a Box
After=network.target

[Service]
Type=simple
User=pi
WorkingDirectory={os.getcwd()}
ExecStart=/usr/bin/python3 {os.getcwd()}/main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
"""
    
    service_path = "/etc/systemd/system/band-in-a-box.service"
    
    try:
        with open("/tmp/band-in-a-box.service", "w") as f:
            f.write(service_content)
        
        if run_command(f"sudo mv /tmp/band-in-a-box.service {service_path}",
                      "Installing systemd service"):
            run_command("sudo systemctl daemon-reload", "Reloading systemd")
            run_command("sudo systemctl enable band-in-a-box.service", 
                       "Enabling auto-start service")
            print("Service installed successfully!")
            print("To start: sudo systemctl start band-in-a-box")
            print("To stop: sudo systemctl stop band-in-a-box")
            return True
    except Exception as e:
        print(f"Error creating service: {e}")
    
    return False


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "service":
        create_systemd_service()
    else:
        setup_raspberry_pi()