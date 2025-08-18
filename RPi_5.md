# Raspberry Pi 5 Migration Guide

This document outlines the changes needed to migrate the Band-in-a-Box project from a Raspberry Pi Zero 2 W to a Raspberry Pi 5.

## Hardware Compatibility Analysis

### ✅ Compatible Components (No Changes Needed)

**GPIO Pin Mappings**
- All GPIO pins used are available on Pi 5:
  - Play/Pause: GPIO 18
  - Stop: GPIO 19
  - Next Song: GPIO 20
  - Previous Song: GPIO 21
  - Select/Menu: GPIO 16
- RPi.GPIO library is compatible with Pi 5

**I2C Display Interface**
- I2C bus 1 (port=1, address=0x3C) works on Pi 5
- OLED display (SSD1306/SH1106) connections unchanged
- luma.oled library is Pi 5 compatible

**Python Dependencies**
- All packages in requirements.txt are Pi 5 compatible:
  - RPi.GPIO>=0.7.1
  - pyserial>=3.5
  - mido>=1.2.10
  - luma.oled>=3.8.1
  - psutil>=5.8.0

### ⚠️ Components Requiring Verification/Changes

**SPI SD Card Module**
- Current pin assignments should work on Pi 5:
  - MISO → GPIO 9 (Pin 21)
  - MOSI → GPIO 10 (Pin 19)
  - SCK → GPIO 11 (Pin 23)
  - CS → GPIO 8 (Pin 24)
- **Action Required**: Test SPI functionality on Pi 5

**UART MIDI Output**
- Currently hardcoded to `/dev/ttyAMA0`
- **Files affected**: `main.py:115`, `midi_player.py:75`
- **Action Required**: Verify UART device path on Pi 5

## Code Changes Required

### 1. SD Card Device Detection (`sd_card_manager.py`)

**Current Issue**: Hardcoded device path
```python
# Line 15
self.device_path = "/dev/mmcblk1"  # May differ on Pi 5
```

**Recommended Fix**: Implement auto-detection
```python
def detect_sd_device(self):
    """Auto-detect secondary SD card device"""
    possible_devices = ["/dev/mmcblk1", "/dev/mmcblk0", "/dev/sda"]
    for device in possible_devices:
        if Path(device).exists():
            return device
    return None
```

### 2. User Permission Handling (`sd_card_manager.py`)

**Current Issue**: Hardcoded 'pi' user
```python
# Line 80
subprocess.run(["sudo", "chown", "-R", "pi:pi", str(self.mount_point)])
```

**Recommended Fix**: Use current user
```python
import getpass
current_user = getpass.getuser()
subprocess.run(["sudo", "chown", "-R", f"{current_user}:{current_user}", str(self.mount_point)])
```

### 3. UART Configuration (`midi_player.py`)

**Current Issue**: Hardcoded UART device
```python
# Line 75
def __init__(self, uart_port: str = "/dev/ttyAMA0"):
```

**Recommended Fix**: Make configurable and add fallbacks
```python
def __init__(self, uart_port: str = None):
    if uart_port is None:
        # Try common UART device paths
        possible_ports = ["/dev/ttyAMA0", "/dev/serial0", "/dev/ttyS0"]
        for port in possible_ports:
            if Path(port).exists():
                uart_port = port
                break
        else:
            uart_port = "/dev/ttyAMA0"  # fallback
```

## Hardware Considerations

### Power Requirements
- Pi 5 requires more power than Pi Zero 2 W
- Ensure power supply can handle increased current draw
- Consider impact on battery-powered setups

### Heat Management
- Pi 5 generates more heat than Pi Zero 2 W
- May require heat sinks or active cooling
- Monitor operating temperature during extended use

### Form Factor
- Pi 5 is larger than Pi Zero 2 W
- Verify enclosure compatibility
- Check cable lengths for connections

## Testing Checklist

### Hardware Tests
- [ ] GPIO button responsiveness
- [ ] I2C OLED display communication
- [ ] SPI SD card module detection and mounting
- [ ] UART MIDI output functionality
- [ ] Power consumption and thermal performance

### Software Tests
- [ ] SD card auto-detection
- [ ] UART device path detection
- [ ] User permission handling
- [ ] All Python dependencies install correctly
- [ ] Service installation and startup

## Migration Steps

1. **Backup Current Setup**
   - Save current SD card image
   - Document working configuration

2. **Prepare Pi 5**
   - Install latest Raspberry Pi OS
   - Enable I2C, SPI, and UART interfaces
   - Install Python dependencies

3. **Update Code**
   - Implement auto-detection changes
   - Test UART device paths
   - Update user handling

4. **Hardware Migration**
   - Transfer connections to Pi 5
   - Verify power supply adequacy
   - Test all interfaces

5. **Validation**
   - Run complete system test
   - Verify MIDI output timing
   - Test all button functions

## Performance Benefits of Pi 5

- **Faster Boot Time**: Quicker startup for live performances
- **Better Processing Power**: Smoother MIDI playback and display updates
- **More RAM**: Better handling of large setlists and MIDI files
- **Improved I/O**: Potentially better UART timing precision

## Potential Issues

- **UART Timing**: Pi 5's different architecture may affect MIDI timing
- **GPIO Timing**: Ensure button debouncing still works correctly
- **Library Compatibility**: Some low-level libraries may need updates
- **Device Enumeration**: Different device paths may require code updates

## Rollback Plan

If issues arise:
1. Keep Pi Zero 2 W setup as backup
2. Document any Pi 5-specific problems
3. Revert to original hardware if performance is affected
4. Consider hybrid approach with Pi 5 for development, Pi Zero 2 W for production