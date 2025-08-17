# Raspberry Pi Band-in-a-Box

A MIDI playback system for live performances using a Raspberry Pi Zero 2 W with physical buttons and display.

## Features

- **MIDI Playback**: Plays MIDI files through UART with proper timing
- **Physical Controls**: 5 momentary buttons for complete control
- **OLED Display**: Shows song information, setlist, and playback status
- **Setlist Management**: JSON-based setlists with multiple sets
- **Song Metadata**: Display artist, key, tempo, duration, and notes
- **Real-time Updates**: Live position tracking and note display

## Hardware Requirements

### Raspberry Pi Setup
- Raspberry Pi Zero 2 W (or any Pi with GPIO)
- MicroSD card (16GB+ recommended)
- Power supply

### Display
- SSD1306 or SH1106 OLED display (128x64 pixels)
- Connected via I2C bus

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
- Select/Menu: GPIO 16

### MIDI Output
- UART TX (GPIO 14) with appropriate MIDI interface circuit
- Standard MIDI output requires:
  - 220Ω resistor
  - 6N138 optocoupler
  - 5-pin DIN connector

## Software Installation

1. **Clone or download this repository**
```bash
git clone <repository-url>
cd rpi_band_in_a_box
```

2. **Run setup script**
```bash
chmod +x setup.py
python3 setup.py
```

3. **Install as system service (optional)**
```bash
python3 setup.py service
```

4. **Prepare music SD card**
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

#### Normal Mode:
- **Play/Pause**: Start/pause/resume current song
- **Stop**: Stop playback and reset to beginning
- **Next**: Move to next song in setlist
- **Previous**: Move to previous song in setlist
- **Select**: Enter setlist selection menu

#### Menu Mode:
- **Next/Previous**: Navigate through available setlists
- **Select**: Choose highlighted setlist
- **Stop**: Exit menu without changing setlist

### Display Information
The OLED shows:
- Current setlist and set names
- Song title and artist
- Musical key and tempo (BPM)
- Song duration and current position (mm:ss)
- Playback state (STOPPED/PLAYING/PAUSED)
- Real-time notes and performance cues

## File Structure
```
rpi_band_in_a_box/
├── main.py              # Main application
├── midi_player.py       # MIDI playback engine
├── display.py          # OLED display interface
├── setup.py            # Installation script
├── requirements.txt    # Python dependencies
├── README.md           # This file
├── setlists/           # JSON setlist files
│   └── example_show.json
└── midi/              # MIDI files directory
```

## Dependencies
- RPi.GPIO: GPIO control
- pyserial: UART communication
- mido: MIDI file parsing (optional)
- luma.oled: OLED display driver
- Pillow: Image processing for display

## Troubleshooting

### Display Issues
- Check I2C connections and address (usually 0x3C)
- Verify I2C is enabled: `sudo raspi-config`
- Test with: `i2cdetect -y 1`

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
The system includes console fallbacks for testing without actual GPIO/display hardware.

### Adding Features
- Modify `main.py` for core functionality
- Update `display.py` for screen layouts
- Extend `midi_player.py` for playback features

## License
This project is open source. See LICENSE file for details.

## Contributing
Pull requests welcome! Please follow existing code style and include tests for new features.