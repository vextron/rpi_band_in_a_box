#!/usr/bin/env python3

import json
import time
import threading
from pathlib import Path
from typing import List, Optional, Dict, Any
from dataclasses import dataclass, asdict
from enum import Enum

import RPi.GPIO as GPIO
from midi_player import MIDIPlayer
from display import BandDisplay
from sd_card_manager import SDCardManager


class PlaybackState(Enum):
    STOPPED = "stopped"
    PLAYING = "playing"
    PAUSED = "paused"


@dataclass
class Song:
    title: str
    artist: str = ""
    midi_file: Optional[str] = None
    duration: Optional[int] = None  # Duration in seconds
    key: str = ""
    tempo: Optional[int] = None  # BPM
    notes: str = ""
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Song':
        return cls(
            title=data.get('title', ''),
            artist=data.get('artist', ''),
            midi_file=data.get('midi_file'),
            duration=data.get('duration'),
            key=data.get('key', ''),
            tempo=data.get('tempo'),
            notes=data.get('notes', '')
        )
    
    def format_duration(self) -> str:
        """Format duration as mm:ss"""
        if self.duration is None:
            return "--:--"
        minutes = self.duration // 60
        seconds = self.duration % 60
        return f"{minutes:02d}:{seconds:02d}"


@dataclass
class Set:
    name: str
    songs: List[Song]
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Set':
        songs = [Song.from_dict(song) for song in data.get('songs', [])]
        return cls(name=data['name'], songs=songs)


@dataclass
class Setlist:
    name: str
    sets: List[Set]
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Setlist':
        sets = [Set.from_dict(set_data) for set_data in data.get('sets', [])]
        return cls(name=data['name'], sets=sets)






class BandInABox:
    def __init__(self):
        self.current_setlist: Optional[Setlist] = None
        self.current_set_index: int = 0
        self.current_song_index: int = 0
        self.playback_state: PlaybackState = PlaybackState.STOPPED
        self.midi_player = MIDIPlayer()
        self.display = BandDisplay()
        self.sd_manager = SDCardManager()
        self.menu_mode = False
        self.available_setlists = []
        self.selected_setlist_index = 0
        
        # GPIO pins for buttons
        self.PLAY_PAUSE_PIN = 18
        self.STOP_PIN = 19
        self.NEXT_PIN = 20
        self.PREV_PIN = 21
        self.SELECT_PIN = 16  # Additional button for setlist selection
        
        self.setup_gpio()
        
    def setup_gpio(self):
        """Setup GPIO pins for button inputs"""
        GPIO.setmode(GPIO.BCM)
        
        # Setup button pins as inputs with pull-up resistors
        pins = [self.PLAY_PAUSE_PIN, self.STOP_PIN, self.NEXT_PIN, self.PREV_PIN, self.SELECT_PIN]
        for pin in pins:
            GPIO.setup(pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)
            
        # Setup button event detection with debouncing
        GPIO.add_event_detect(self.PLAY_PAUSE_PIN, GPIO.FALLING, 
                            callback=self.play_pause_callback, bouncetime=300)
        GPIO.add_event_detect(self.STOP_PIN, GPIO.FALLING, 
                            callback=self.stop_callback, bouncetime=300)
        GPIO.add_event_detect(self.NEXT_PIN, GPIO.FALLING, 
                            callback=self.next_callback, bouncetime=300)
        GPIO.add_event_detect(self.PREV_PIN, GPIO.FALLING, 
                            callback=self.prev_callback, bouncetime=300)
        GPIO.add_event_detect(self.SELECT_PIN, GPIO.FALLING, 
                            callback=self.select_callback, bouncetime=300)
        
    def load_setlist(self, setlist_name: str) -> bool:
        """Load a setlist from SD card"""
        try:
            setlist_path = self.sd_manager.get_setlist_path(setlist_name)
            if not setlist_path:
                print(f"Setlist not found: {setlist_name}")
                return False
                
            with open(setlist_path, 'r') as f:
                data = json.load(f)
            self.current_setlist = Setlist.from_dict(data)
            self.current_set_index = 0
            self.current_song_index = 0
            return True
        except (FileNotFoundError, json.JSONDecodeError, KeyError) as e:
            print(f"Error loading setlist: {e}")
            return False
            
    def get_available_setlists(self) -> List[str]:
        """Get list of available setlist files from SD card"""
        return self.sd_manager.get_available_setlists()
        
    def get_current_song(self) -> Optional[Song]:
        """Get the currently selected song"""
        if not self.current_setlist:
            return None
        if self.current_set_index >= len(self.current_setlist.sets):
            return None
        current_set = self.current_setlist.sets[self.current_set_index]
        if self.current_song_index >= len(current_set.songs):
            return None
        return current_set.songs[self.current_song_index]
        
    def get_current_set_name(self) -> str:
        """Get the current set name"""
        if not self.current_setlist or self.current_set_index >= len(self.current_setlist.sets):
            return "No Set"
        return self.current_setlist.sets[self.current_set_index].name
        
    def get_current_setlist_name(self) -> str:
        """Get the current setlist name"""
        return self.current_setlist.name if self.current_setlist else "No Setlist"
        
    def play_pause_callback(self, channel):
        """Handle play/pause button press"""
        if self.menu_mode:
            return  # Ignore in menu mode
            
        if self.playback_state == PlaybackState.STOPPED:
            self.play()
        elif self.playback_state == PlaybackState.PLAYING:
            self.pause()
        elif self.playback_state == PlaybackState.PAUSED:
            self.resume()
            
    def stop_callback(self, channel):
        """Handle stop button press"""
        if self.menu_mode:
            self.exit_menu_mode()
        else:
            self.stop()
        
    def next_callback(self, channel):
        """Handle next button press"""
        if self.menu_mode:
            self.navigate_menu(1)
        else:
            self.next_song()
        
    def prev_callback(self, channel):
        """Handle previous button press"""
        if self.menu_mode:
            self.navigate_menu(-1)
        else:
            self.previous_song()
            
    def select_callback(self, channel):
        """Handle select button press (long press to enter menu)"""
        if self.menu_mode:
            self.select_setlist()
        else:
            self.enter_menu_mode()
        
    def play(self):
        """Start playing current song"""
        current_song = self.get_current_song()
        if current_song and current_song.midi_file:
            # Get full path to MIDI file from SD card
            midi_path = self.sd_manager.get_midi_file_path(current_song.midi_file)
            if midi_path and self.midi_player.load_file(str(midi_path)):
                self.midi_player.play()
                self.playback_state = PlaybackState.PLAYING
            else:
                print(f"MIDI file not found: {current_song.midi_file}")
            
    def pause(self):
        """Pause current song"""
        if self.playback_state == PlaybackState.PLAYING:
            self.midi_player.pause()
            self.playback_state = PlaybackState.PAUSED
            
    def resume(self):
        """Resume paused song"""
        if self.playback_state == PlaybackState.PAUSED:
            self.midi_player.resume()
            self.playback_state = PlaybackState.PLAYING
            
    def stop(self):
        """Stop current song and reset to beginning"""
        self.midi_player.stop()
        self.playback_state = PlaybackState.STOPPED
        
    def next_song(self):
        """Move to next song in setlist"""
        if not self.current_setlist:
            return
            
        current_set = self.current_setlist.sets[self.current_set_index]
        
        if self.current_song_index < len(current_set.songs) - 1:
            self.current_song_index += 1
        elif self.current_set_index < len(self.current_setlist.sets) - 1:
            self.current_set_index += 1
            self.current_song_index = 0
            
        self.stop()
        
    def previous_song(self):
        """Move to previous song in setlist"""
        if not self.current_setlist:
            return
            
        if self.current_song_index > 0:
            self.current_song_index -= 1
        elif self.current_set_index > 0:
            self.current_set_index -= 1
            self.current_song_index = len(self.current_setlist.sets[self.current_set_index].songs) - 1
            
        self.stop()
        
    def enter_menu_mode(self):
        """Enter setlist selection menu"""
        self.menu_mode = True
        self.available_setlists = self.get_available_setlists()
        if not self.available_setlists:
            self.display.show_message("No setlists found!")
            self.menu_mode = False
            return
        self.selected_setlist_index = 0
        
    def exit_menu_mode(self):
        """Exit setlist selection menu"""
        self.menu_mode = False
        
    def navigate_menu(self, direction: int):
        """Navigate through setlist menu"""
        if not self.available_setlists:
            return
        self.selected_setlist_index += direction
        if self.selected_setlist_index < 0:
            self.selected_setlist_index = len(self.available_setlists) - 1
        elif self.selected_setlist_index >= len(self.available_setlists):
            self.selected_setlist_index = 0
            
    def select_setlist(self):
        """Select the currently highlighted setlist"""
        if not self.available_setlists:
            return
        
        selected_name = self.available_setlists[self.selected_setlist_index]
        
        if self.load_setlist(selected_name):
            self.display.show_message(f"Loaded: {selected_name}")
            self.stop()  # Stop any current playback
        else:
            self.display.show_message("Error loading setlist!")
            
        self.exit_menu_mode()
        
    def update_display(self):
        """Update the display with current information"""
        # Check SD card status first
        if not self.sd_manager.is_mounted:
            if not self.sd_manager.mount_sd_card():
                self.display.show_message("Insert Music SD Card")
                return
                
        if self.menu_mode:
            # Show setlist selection menu
            if not self.available_setlists:
                self.available_setlists = self.get_available_setlists()
                if not self.available_setlists:
                    self.display.show_message("No setlists on SD card")
                    self.exit_menu_mode()
                    return
                    
            self.display.show_menu("Select Setlist:", self.available_setlists, 
                                 self.selected_setlist_index)
        else:
            # Show normal playback display
            current_song = self.get_current_song()
            setlist_name = self.get_current_setlist_name()
            set_name = self.get_current_set_name()
            position = self.midi_player.get_position_formatted()
            notes = self.midi_player.current_notes
            
            self.display.update(setlist_name, set_name, current_song, 
                              position, notes, self.playback_state.value)
        
    def run(self):
        """Main application loop"""
        try:
            print("Band in a Box started. Press Ctrl+C to exit.")
            last_time = time.time()
            
            while True:
                current_time = time.time()
                delta_time = current_time - last_time
                last_time = current_time
                
                # MIDI player updates its own position internally
                
                # Update display every 100ms
                self.update_display()
                
                time.sleep(0.1)
                
        except KeyboardInterrupt:
            print("\nShutting down...")
        finally:
            GPIO.cleanup()


if __name__ == "__main__":
    app = BandInABox()
    
    # Initialize SD card and load a default setlist if available
    print("Initializing music SD card...")
    if app.sd_manager.mount_sd_card():
        print("Music SD card mounted successfully")
        
        # Create directory structure if needed
        app.sd_manager.create_directory_structure()
        
        # Load a default setlist if available
        setlists = app.get_available_setlists()
        if setlists:
            print(f"Loading default setlist: {setlists[0]}")
            app.load_setlist(setlists[0])
        else:
            print("No setlists found on SD card")
    else:
        print("Warning: Music SD card not detected")
        
    app.run()