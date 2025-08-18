# Raspberry Pi Band-in-a-Box

A MIDI playback system for live performances using a Raspberry Pi 5 with physical buttons and touchscreen display.

## Features

- **MIDI Playback**: Plays MIDI files through UART with proper timing
- **Physical Controls**: 4 momentary buttons for transport control
- **Touchscreen Interface**: 800x480 display shows song information and setlist selection
- **Setlist Management**: JSON-based setlists with touch selection
- **Song Metadata**: Rich display of artist, key, tempo, duration, and notes
- **Real-time Updates**: Live position tracking with progress bar

## Hardware Requirements

### Raspberry Pi Setup
- Raspberry Pi 5 (or any Pi with GPIO and sufficient processing power)
- MicroSD card (16GB+ recommended)
- Power supply (USB-C, 5V/3A minimum for Pi 5)

### Display
- 4.3" touchscreen display (800x480 pixels)
- Connected via MIPI DSI (driver-free on Pi 5)
- Touch interface for setlist selection

### Music SD Card Module
- SPI SD card module for storing setlists and MIDI files
- Connections:
  - VCC → 3.3V (Pin 1)
  - GND → Ground (Pin 6)
  - MISO → GPIO 9 (Pin 21)
  - MOSI → GPIO 10 (Pin 19)
  - SCK → GPIO 11 (Pin 23)
  - CS → GPIO 8 (Pin 24)

### Buttons (with pull-up resistors)
- Play/Pause: GPIO 18
- Stop: GPIO 19
- Next Song: GPIO 20
- Previous Song: GPIO 21
(Setlist selection moved to touchscreen interface)

### MIDI Output
- UART TX (GPIO 14) with appropriate MIDI interface circuit
- Standard MIDI output requires:
  - 220Ω resistor
  - 6N138 optocoupler
  - 5-pin DIN connector

## Software Installation

### Prerequisites for Raspberry Pi 5

1. **Install Raspberry Pi OS with Desktop** (required for GUI)
```bash
# Use Raspberry Pi Imager to install "Raspberry Pi OS (64-bit)" with desktop
# Enable SSH, I2C, SPI, and UART in raspi-config if needed
sudo raspi-config
```

2. **Update system packages**
```bash
sudo apt update && sudo apt upgrade -y
```

3. **Install required system packages**
```bash
sudo apt install -y python3-pip python3-tk git
```

### Application Installation

1. **Clone the repository**
```bash
cd /home/pi
git clone <repository-url>
cd rpi_band_in_a_box
```

2. **Install Python dependencies**
```bash
pip3 install -r requirements.txt
```

3. **Make scripts executable**
```bash
chmod +x setup.py
chmod +x main.py
```

4. **Test the application**
```bash
python3 main.py
# Press Escape to exit fullscreen mode for testing
```

### Auto-Startup Configuration

#### Method 1: Systemd Service (Recommended)

1. **Create the service file**
```bash
sudo nano /etc/systemd/system/band-in-a-box.service
```

2. **Add the following content:**
```ini
[Unit]
Description=Band in a Box MIDI Player
After=graphical-session.target
Wants=graphical-session.target

[Service]
Type=simple
User=pi
Group=pi
WorkingDirectory=/home/pi/rpi_band_in_a_box
Environment=DISPLAY=:0
Environment=XAUTHORITY=/home/pi/.Xauthority
ExecStartPre=/bin/sleep 10
ExecStart=/usr/bin/python3 /home/pi/rpi_band_in_a_box/main.py
Restart=always
RestartSec=5

[Install]
WantedBy=graphical-session.target
```

3. **Enable and start the service**
```bash
sudo systemctl daemon-reload
sudo systemctl enable band-in-a-box.service
sudo systemctl start band-in-a-box.service
```

4. **Check service status**
```bash
sudo systemctl status band-in-a-box.service
```

#### Method 2: Desktop Autostart

1. **Create autostart directory**
```bash
mkdir -p /home/pi/.config/autostart
```

2. **Create autostart file**
```bash
nano /home/pi/.config/autostart/band-in-a-box.desktop
```

3. **Add the following content:**
```ini
[Desktop Entry]
Type=Application
Name=Band in a Box
Exec=/usr/bin/python3 /home/pi/rpi_band_in_a_box/main.py
Hidden=false
NoDisplay=false
X-GNOME-Autostart-enabled=true
```

### Fullscreen Configuration

The application automatically starts in fullscreen mode. To configure this:

1. **Edit the touchscreen display settings** (if needed):
```bash
nano /home/pi/rpi_band_in_a_box/touchscreen_display.py
```

2. **Modify the fullscreen parameter** in the TouchscreenDisplay class:
```python
def __init__(self, width=800, height=480, fullscreen=True):
    # Set fullscreen=False for windowed mode during development
```

3. **For kiosk mode** (hide desktop, only show application):
```bash
# Edit the autostart file to include kiosk mode
nano /home/pi/.config/autostart/band-in-a-box.desktop
```

Add these lines for true kiosk mode:
```ini
[Desktop Entry]
Type=Application
Name=Band in a Box Kiosk
Exec=sh -c 'sleep 10 && /usr/bin/python3 /home/pi/rpi_band_in_a_box/main.py'
Hidden=false
NoDisplay=false
X-GNOME-Autostart-enabled=true
```

### Disable Screen Blanking (Optional)

To prevent the screen from going black during performances:

1. **Edit the autostart to disable screen blanking:**
```bash
nano /home/pi/.config/autostart/disable-blanking.desktop
```

2. **Add the following content:**
```ini
[Desktop Entry]
Type=Application
Name=Disable Screen Blanking
Exec=sh -c 'xset s off && xset -dpms && xset s noblank'
Hidden=false
NoDisplay=false
X-GNOME-Autostart-enabled=true
```

### Boot to Desktop Automatically

Ensure the Pi boots to desktop (required for GUI):

```bash
sudo raspi-config
# Navigate to: System Options > Boot / Auto Login > Desktop Autologin
```

### Prepare Music SD Card

```bash
python3 prepare_music_sd.py
```

## Configuration

### Music SD Card Setup
The system uses a separate SD card for storing setlists and MIDI files. This allows you to:
- Swap different shows by changing SD cards
- Keep music files separate from the system
- Easily backup and share setlists

**Directory Structure on Music SD Card:**
```
/mnt/music_sd/
├── setlists/           # JSON setlist files
│   ├── rock_show.json
│   └── jazz_night.json
└── midi/              # MIDI files
    ├── song1.mid
    ├── artist_name/
    │   └── song2.mid
    └── genre/
        └── song3.mid
```

### Setlist Format
Create JSON files in the `setlists/` directory:

```json
{
  "name": "Concert Name",
  "sets": [
    {
      "name": "Set 1",
      "songs": [
        {
          "title": "Song Title",
          "artist": "Artist Name",
          "midi_file": "midi/song.mid",
          "duration": 240,
          "key": "C Major",
          "tempo": 120,
          "notes": "Performance notes"
        }
      ]
    }
  ]
}
```

### MIDI Files
- Place MIDI files in the `midi/` directory
- Reference them in setlists using relative paths
- Standard MIDI format (.mid) supported

## Usage

### Basic Operation
1. **Power on** - System starts automatically if service is installed
2. **Select Setlist** - Press Select button to browse available setlists
3. **Navigate** - Use Next/Previous to move through songs
4. **Play** - Press Play/Pause to start current song
5. **Control** - Use Stop to halt and reset, Play/Pause to pause/resume

### Button Functions

#### Physical Buttons:
- **Play/Pause**: Start/pause/resume current song
- **Stop**: Stop playback and reset to beginning
- **Next**: Move to next song in setlist
- **Previous**: Move to previous song in setlist

#### Touchscreen Interface:
- **Setlist Selection**: Touch to select from available setlists
- **Load Setlist**: Touch "Load Selected Setlist" to load chosen setlist
- **Song Information**: View current song details, progress, and notes

### Display Information
The touchscreen shows:
- Current setlist and set names
- Song title and artist (large, readable fonts)
- Musical key and tempo (BPM)
- Progress bar with current position and duration
- Playback state with color coding (STOPPED=red/PLAYING=green/PAUSED=yellow)
- Real-time notes and performance cues
- Available setlists for touch selection

## File Structure
```
rpi_band_in_a_box/
├── main.py                 # Main application
├── midi_player.py          # MIDI playback engine
├── touchscreen_display.py  # Touchscreen interface
├── sd_card_manager.py      # SD card management
├── setup.py               # Installation script
├── requirements.txt       # Python dependencies
├── README.md              # This file
├── RPi_5.md              # Pi 5 migration guide
├── setlists/             # JSON setlist files
│   └── example_show.json
└── midi/                # MIDI files directory
```

## Dependencies
- RPi.GPIO: GPIO control
- pyserial: UART communication
- mido: MIDI file parsing (optional)
- tkinter: GUI framework (built into Python)
- psutil: System utilities

## Troubleshooting

### Display Issues
- Ensure touchscreen is properly connected via MIPI DSI
- Verify display is detected: `lsusb` and `dmesg | grep -i touch`
- For development, press Escape to exit fullscreen mode
- Ensure X11 or Wayland is running for GUI support

### Auto-Startup Issues

**Service won't start:**
```bash
# Check service logs
sudo journalctl -u band-in-a-box.service -f

# Common fixes:
sudo systemctl daemon-reload
sudo systemctl restart band-in-a-box.service
```

**GUI doesn't appear:**
```bash
# Verify desktop environment is running
echo $DISPLAY  # Should show :0
ps aux | grep -i x11  # Should show X11 processes

# Check X11 permissions
xhost +local:
```

**Application crashes on startup:**
```bash
# Test manually first
cd /home/pi/rpi_band_in_a_box
python3 main.py

# Check Python path and permissions
which python3
ls -la /home/pi/rpi_band_in_a_box/
```

**Screen stays black:**
```bash
# Verify autostart files
ls -la /home/pi/.config/autostart/
cat /home/pi/.config/autostart/band-in-a-box.desktop

# Check if screen blanking is disabled
xset q | grep timeout
```

### MIDI Output
- Verify UART is enabled and not used by console
- Check MIDI interface circuit connections
- Test with oscilloscope or MIDI monitor

### Button Response
- Check GPIO connections and pull-up resistors
- Verify pin assignments in code match hardware
- Test individual pins with multimeter

### File Issues
- Ensure JSON files are valid format
- Check MIDI file paths are correct
- Verify file permissions

## Development

### Running in Development Mode
```bash
python3 main.py
```

### Testing Without Hardware
The touchscreen interface can run on any desktop environment for development and testing.

### Adding Features
- Modify `main.py` for core functionality
- Update `touchscreen_display.py` for GUI enhancements
- Extend `midi_player.py` for playback features

## License
This project is open source. See LICENSE file for details.

## Contributing
Pull requests welcome! Please follow existing code style and include tests for new features.