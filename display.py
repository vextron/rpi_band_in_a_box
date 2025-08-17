#!/usr/bin/env python3

import time
from typing import Optional
from PIL import Image, ImageDraw, ImageFont
from luma.core.interface.serial import i2c, spi
from luma.core.render import canvas
from luma.oled.device import ssd1306, sh1106


class BandDisplay:
    def __init__(self, display_type="ssd1306", interface="i2c", width=128, height=64):
        """Initialize display hardware"""
        self.width = width
        self.height = height
        self.device = None
        self.font_small = None
        self.font_medium = None
        self.font_large = None
        
        try:
            # Initialize display interface
            if interface == "i2c":
                serial = i2c(port=1, address=0x3C)
            elif interface == "spi":
                serial = spi(device=0, port=0)
            else:
                raise ValueError(f"Unsupported interface: {interface}")
                
            # Initialize display device
            if display_type == "ssd1306":
                self.device = ssd1306(serial, width=width, height=height)
            elif display_type == "sh1106":
                self.device = sh1106(serial, width=width, height=height)
            else:
                raise ValueError(f"Unsupported display type: {display_type}")
                
            # Load fonts (fallback to default if not available)
            try:
                self.font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 8)
                self.font_medium = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 10)
                self.font_large = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 12)
            except OSError:
                # Use default font if TrueType fonts are not available
                self.font_small = ImageFont.load_default()
                self.font_medium = ImageFont.load_default()
                self.font_large = ImageFont.load_default()
                
            print(f"Display initialized: {display_type} {width}x{height} via {interface}")
            
        except Exception as e:
            print(f"Failed to initialize display: {e}")
            print("Running in console mode")
            self.device = None
            
    def clear(self):
        """Clear the display"""
        if self.device:
            self.device.clear()
            
    def update(self, setlist_name: str, set_name: str, song, 
              position: str, notes: str, state: str):
        """Update display with current information"""
        
        if not self.device:
            # Console mode fallback
            self._update_console(setlist_name, set_name, song, position, notes, state)
            return
            
        with canvas(self.device) as draw:
            y = 0
            
            # Line 1: Setlist / Set
            setlist_info = f"{setlist_name} / {set_name}"
            if len(setlist_info) > 20:
                setlist_info = setlist_info[:17] + "..."
            draw.text((0, y), setlist_info, font=self.font_small, fill="white")
            y += 10
            
            if song:
                # Line 2: Song title
                song_title = song.title
                if len(song_title) > 18:
                    song_title = song_title[:15] + "..."
                draw.text((0, y), song_title, font=self.font_large, fill="white")
                y += 14
                
                # Line 3: Artist
                artist = song.artist
                if len(artist) > 20:
                    artist = artist[:17] + "..."
                draw.text((0, y), f"by {artist}", font=self.font_small, fill="white")
                y += 10
                
                # Line 4: Key and Tempo
                key_tempo = f"Key: {song.key}  Tempo: {song.tempo} BPM" if song.tempo else f"Key: {song.key}"
                if len(key_tempo) > 25:
                    key_tempo = key_tempo[:22] + "..."
                draw.text((0, y), key_tempo, font=self.font_small, fill="white")
                y += 10
                
                # Line 5: Duration and Position
                duration_str = song.format_duration()
                time_info = f"{position} / {duration_str}  [{state.upper()}]"
                draw.text((0, y), time_info, font=self.font_small, fill="white")
                y += 10
                
                # Line 6: Notes (if available and space permits)
                if notes and y < self.height - 8:
                    notes_display = notes
                    if len(notes_display) > 25:
                        notes_display = notes_display[:22] + "..."
                    draw.text((0, y), notes_display, font=self.font_small, fill="white")
                    
            else:
                # No song selected
                draw.text((0, y), "No song selected", font=self.font_medium, fill="white")
                y += 12
                draw.text((0, y), f"State: {state.upper()}", font=self.font_small, fill="white")
                
    def _update_console(self, setlist_name: str, set_name: str, song, 
                       position: str, notes: str, state: str):
        """Console mode display (for testing without hardware)"""
        print("\n" + "="*60)
        print(f"Setlist: {setlist_name} / Set: {set_name}")
        
        if song:
            print(f"Song: {song.title}")
            print(f"Artist: {song.artist}")
            print(f"Key: {song.key}  Tempo: {song.tempo} BPM" if song.tempo else f"Key: {song.key}")
            print(f"Duration: {song.format_duration()}")
            print(f"Position: {position}")
            print(f"State: {state.upper()}")
            if notes:
                print(f"Notes: {notes}")
            if song.notes:
                print(f"Song Notes: {song.notes}")
        else:
            print("No song selected")
            print(f"State: {state.upper()}")
        print("="*60)
        
    def show_menu(self, title: str, items: list, selected_index: int = 0):
        """Show a menu on the display"""
        if not self.device:
            # Console mode
            print(f"\n--- {title} ---")
            for i, item in enumerate(items):
                marker = ">" if i == selected_index else " "
                print(f"{marker} {item}")
            return
            
        with canvas(self.device) as draw:
            y = 0
            
            # Title
            draw.text((0, y), title, font=self.font_medium, fill="white")
            y += 14
            
            # Menu items (show up to 4 items)
            visible_items = 4
            start_idx = max(0, selected_index - visible_items // 2)
            end_idx = min(len(items), start_idx + visible_items)
            
            for i in range(start_idx, end_idx):
                item = items[i]
                if len(item) > 18:
                    item = item[:15] + "..."
                    
                # Highlight selected item
                if i == selected_index:
                    # Draw selection background
                    draw.rectangle((0, y-1, self.width, y+9), fill="white")
                    draw.text((2, y), f"> {item}", font=self.font_small, fill="black")
                else:
                    draw.text((2, y), f"  {item}", font=self.font_small, fill="white")
                y += 10
                
    def show_message(self, message: str, duration: float = 2.0):
        """Show a temporary message"""
        if not self.device:
            print(f"Message: {message}")
            return
            
        with canvas(self.device) as draw:
            # Center the message
            y = self.height // 2 - 6
            
            # Word wrap for long messages
            words = message.split()
            lines = []
            current_line = ""
            
            for word in words:
                test_line = current_line + " " + word if current_line else word
                if len(test_line) <= 20:  # Max chars per line
                    current_line = test_line
                else:
                    if current_line:
                        lines.append(current_line)
                    current_line = word
            if current_line:
                lines.append(current_line)
                
            # Display lines
            for line in lines[:3]:  # Max 3 lines
                x = (self.width - len(line) * 6) // 2  # Center text
                draw.text((x, y), line, font=self.font_medium, fill="white")
                y += 12