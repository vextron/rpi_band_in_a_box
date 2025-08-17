#!/usr/bin/env python3

import os
import subprocess
import time
import logging
from pathlib import Path
from typing import Optional, List


class SDCardManager:
    def __init__(self, mount_point: str = "/mnt/music_sd"):
        """Initialize SD card manager for secondary SD card module"""
        self.mount_point = Path(mount_point)
        self.device_path = "/dev/mmcblk1"  # Secondary SD card device
        self.partition_path = f"{self.device_path}p1"  # First partition
        self.is_mounted = False
        self.logger = logging.getLogger(__name__)
        
        # Create mount point if it doesn't exist
        self.mount_point.mkdir(parents=True, exist_ok=True)
        
    def detect_sd_card(self) -> bool:
        """Check if SD card is physically present"""
        try:
            # Check if the device exists
            if Path(self.device_path).exists():
                return True
                
            # Alternative: Check for SPI SD card module
            # Look for mmc devices
            mmc_devices = list(Path("/sys/class/mmc_host").glob("mmc*"))
            for device in mmc_devices:
                if device.name != "mmc0":  # mmc0 is usually the boot SD
                    return True
                    
            return False
        except Exception as e:
            self.logger.error(f"Error detecting SD card: {e}")
            return False
            
    def mount_sd_card(self) -> bool:
        """Mount the secondary SD card"""
        try:
            # Check if already mounted
            if self.is_mounted:
                return True
                
            # Check if SD card is detected
            if not self.detect_sd_card():
                self.logger.warning("No secondary SD card detected")
                return False
                
            # Wait for device to be ready
            max_attempts = 10
            for attempt in range(max_attempts):
                if Path(self.partition_path).exists():
                    break
                time.sleep(0.5)
            else:
                self.logger.error(f"SD card partition not found: {self.partition_path}")
                return False
                
            # Unmount if already mounted elsewhere
            subprocess.run(["sudo", "umount", str(self.partition_path)], 
                          capture_output=True)
            
            # Mount the SD card
            result = subprocess.run([
                "sudo", "mount", "-t", "auto", 
                self.partition_path, str(self.mount_point)
            ], capture_output=True, text=True)
            
            if result.returncode == 0:
                self.is_mounted = True
                self.logger.info(f"SD card mounted at {self.mount_point}")
                
                # Set permissions for pi user
                subprocess.run([
                    "sudo", "chown", "-R", "pi:pi", str(self.mount_point)
                ], capture_output=True)
                
                return True
            else:
                self.logger.error(f"Failed to mount SD card: {result.stderr}")
                return False
                
        except Exception as e:
            self.logger.error(f"Error mounting SD card: {e}")
            return False
            
    def unmount_sd_card(self) -> bool:
        """Safely unmount the SD card"""
        try:
            if not self.is_mounted:
                return True
                
            result = subprocess.run([
                "sudo", "umount", str(self.mount_point)
            ], capture_output=True, text=True)
            
            if result.returncode == 0:
                self.is_mounted = False
                self.logger.info("SD card unmounted successfully")
                return True
            else:
                self.logger.error(f"Failed to unmount SD card: {result.stderr}")
                return False
                
        except Exception as e:
            self.logger.error(f"Error unmounting SD card: {e}")
            return False
            
    def get_setlists_path(self) -> Path:
        """Get the path to setlists directory on SD card"""
        return self.mount_point / "setlists"
        
    def get_midi_path(self) -> Path:
        """Get the path to MIDI files directory on SD card"""
        return self.mount_point / "midi"
        
    def get_available_setlists(self) -> List[str]:
        """Get list of available setlist files from SD card"""
        try:
            if not self.is_mounted:
                if not self.mount_sd_card():
                    return []
                    
            setlists_dir = self.get_setlists_path()
            if not setlists_dir.exists():
                self.logger.warning(f"Setlists directory not found: {setlists_dir}")
                return []
                
            setlists = []
            for file_path in setlists_dir.glob("*.json"):
                setlists.append(file_path.stem)
                
            return sorted(setlists)
            
        except Exception as e:
            self.logger.error(f"Error getting setlists: {e}")
            return []
            
    def get_setlist_path(self, setlist_name: str) -> Optional[Path]:
        """Get full path to a specific setlist file"""
        try:
            if not self.is_mounted:
                if not self.mount_sd_card():
                    return None
                    
            setlist_path = self.get_setlists_path() / f"{setlist_name}.json"
            if setlist_path.exists():
                return setlist_path
            else:
                self.logger.warning(f"Setlist not found: {setlist_path}")
                return None
                
        except Exception as e:
            self.logger.error(f"Error getting setlist path: {e}")
            return None
            
    def get_midi_file_path(self, midi_filename: str) -> Optional[Path]:
        """Get full path to a MIDI file on SD card"""
        try:
            if not self.is_mounted:
                if not self.mount_sd_card():
                    return None
                    
            # Handle relative paths from setlist files
            if midi_filename.startswith("midi/"):
                midi_filename = midi_filename[5:]  # Remove "midi/" prefix
                
            midi_path = self.get_midi_path() / midi_filename
            if midi_path.exists():
                return midi_path
            else:
                self.logger.warning(f"MIDI file not found: {midi_path}")
                return None
                
        except Exception as e:
            self.logger.error(f"Error getting MIDI file path: {e}")
            return None
            
    def check_sd_card_health(self) -> dict:
        """Check SD card health and space"""
        try:
            if not self.is_mounted:
                return {"status": "not_mounted"}
                
            # Get disk usage
            result = subprocess.run([
                "df", "-h", str(self.mount_point)
            ], capture_output=True, text=True)
            
            if result.returncode == 0:
                lines = result.stdout.strip().split('\n')
                if len(lines) >= 2:
                    fields = lines[1].split()
                    return {
                        "status": "healthy",
                        "total_space": fields[1],
                        "used_space": fields[2], 
                        "available_space": fields[3],
                        "usage_percent": fields[4]
                    }
                    
            return {"status": "unknown"}
            
        except Exception as e:
            self.logger.error(f"Error checking SD card health: {e}")
            return {"status": "error", "error": str(e)}
            
    def create_directory_structure(self) -> bool:
        """Create the required directory structure on SD card"""
        try:
            if not self.is_mounted:
                if not self.mount_sd_card():
                    return False
                    
            # Create directories
            directories = [
                self.get_setlists_path(),
                self.get_midi_path()
            ]
            
            for directory in directories:
                directory.mkdir(parents=True, exist_ok=True)
                self.logger.info(f"Created directory: {directory}")
                
            # Set proper permissions
            subprocess.run([
                "sudo", "chmod", "-R", "755", str(self.mount_point)
            ], capture_output=True)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error creating directory structure: {e}")
            return False
            
    def __del__(self):
        """Cleanup when object is destroyed"""
        try:
            self.unmount_sd_card()
        except:
            pass