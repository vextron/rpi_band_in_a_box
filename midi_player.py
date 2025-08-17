#!/usr/bin/env python3

import time
import threading
import struct
from typing import Optional, List, Tuple, Callable
from pathlib import Path
import serial


class MIDIEvent:
    def __init__(self, delta_time: int, event_type: int, data: bytes):
        self.delta_time = delta_time
        self.event_type = event_type
        self.data = data
        self.timestamp = 0.0


class MIDIFile:
    def __init__(self, filepath: str):
        self.filepath = filepath
        self.events: List[MIDIEvent] = []
        self.tempo = 120  # Default BPM
        self.ticks_per_quarter = 480  # Default MIDI resolution
        self.time_signature = (4, 4)
        self.key_signature = ""
        self.total_duration = 0.0
        self.text_events = []  # Store text/lyric events for notes display
        
    def load(self) -> bool:
        """Load and parse MIDI file"""
        try:
            with open(self.filepath, 'rb') as f:
                data = f.read()
            return self._parse_midi(data)
        except FileNotFoundError:
            print(f"MIDI file not found: {self.filepath}")
            return False
        except Exception as e:
            print(f"Error loading MIDI file: {e}")
            return False
            
    def _parse_midi(self, data: bytes) -> bool:
        """Parse MIDI file data"""
        # TODO: Implement full MIDI file parsing
        # This is a simplified version - in practice you'd want to use
        # a library like mido or implement full MIDI parsing
        
        # For now, create some dummy events for testing
        self.events = []
        self.tempo = 120
        self.total_duration = 300.0  # 5 minutes default
        
        # Add some test text events
        self.text_events = [
            (0.0, "Song starting"),
            (30.0, "Verse 1"),
            (60.0, "Chorus"),
            (120.0, "Guitar solo"),
            (180.0, "Final chorus")
        ]
        
        return True
        
    def get_events_at_time(self, current_time: float) -> List[Tuple[float, str]]:
        """Get text events that should be displayed at current time"""
        current_events = []
        for timestamp, text in self.text_events:
            if abs(timestamp - current_time) < 1.0:  # Within 1 second
                current_events.append((timestamp, text))
        return current_events


class UARTMIDIOutput:
    def __init__(self, port: str = "/dev/ttyAMA0", baudrate: int = 31250):
        """Initialize UART MIDI output"""
        self.port = port
        self.baudrate = baudrate
        self.serial_port = None
        self.is_connected = False
        
    def connect(self) -> bool:
        """Connect to UART port"""
        try:
            self.serial_port = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                bytesize=8,
                parity='N',
                stopbits=1,
                timeout=0.1
            )
            self.is_connected = True
            return True
        except Exception as e:
            print(f"Failed to connect to UART: {e}")
            return False
            
    def disconnect(self):
        """Disconnect from UART port"""
        if self.serial_port:
            self.serial_port.close()
            self.is_connected = False
            
    def send_midi_bytes(self, data: bytes):
        """Send MIDI data to UART"""
        if self.is_connected and self.serial_port:
            try:
                self.serial_port.write(data)
            except Exception as e:
                print(f"Error sending MIDI data: {e}")


class MIDIPlayer:
    def __init__(self, uart_port: str = "/dev/ttyAMA0"):
        self.uart_output = UARTMIDIOutput(uart_port)
        self.current_file: Optional[MIDIFile] = None
        self.current_position = 0.0  # Current position in seconds
        self.is_playing = False
        self.is_paused = False
        self.playback_thread: Optional[threading.Thread] = None
        self.current_notes = ""
        self.stop_event = threading.Event()
        
        # Callbacks
        self.on_position_change: Optional[Callable[[float], None]] = None
        self.on_notes_change: Optional[Callable[[str], None]] = None
        
    def load_file(self, filepath: str) -> bool:
        """Load a MIDI file"""
        if not Path(filepath).exists():
            print(f"MIDI file not found: {filepath}")
            return False
            
        self.current_file = MIDIFile(filepath)
        success = self.current_file.load()
        if success:
            self.current_position = 0.0
            self.current_notes = ""
        return success
        
    def play(self):
        """Start playing the loaded MIDI file"""
        if not self.current_file:
            print("No MIDI file loaded")
            return
            
        if not self.uart_output.is_connected:
            if not self.uart_output.connect():
                print("Failed to connect to UART for MIDI output")
                return
                
        self.is_playing = True
        self.is_paused = False
        self.stop_event.clear()
        
        # Start playback thread
        self.playback_thread = threading.Thread(target=self._playback_loop)
        self.playback_thread.daemon = True
        self.playback_thread.start()
        
    def pause(self):
        """Pause MIDI playback"""
        self.is_paused = True
        self.is_playing = False
        # Send all notes off MIDI message
        self._send_all_notes_off()
        
    def resume(self):
        """Resume MIDI playback"""
        if self.current_file:
            self.is_paused = False
            self.is_playing = True
            
    def stop(self):
        """Stop MIDI playback and reset position"""
        self.is_playing = False
        self.is_paused = False
        self.stop_event.set()
        
        # Wait for playback thread to finish
        if self.playback_thread and self.playback_thread.is_alive():
            self.playback_thread.join(timeout=1.0)
            
        # Send all notes off and reset
        self._send_all_notes_off()
        self.current_position = 0.0
        self.current_notes = ""
        
        if self.on_position_change:
            self.on_position_change(self.current_position)
        if self.on_notes_change:
            self.on_notes_change(self.current_notes)
            
    def get_position_formatted(self) -> str:
        """Get current position as mm:ss"""
        minutes = int(self.current_position) // 60
        seconds = int(self.current_position) % 60
        return f"{minutes:02d}:{seconds:02d}"
        
    def get_duration_formatted(self) -> str:
        """Get total duration as mm:ss"""
        if not self.current_file:
            return "--:--"
        minutes = int(self.current_file.total_duration) // 60
        seconds = int(self.current_file.total_duration) % 60
        return f"{minutes:02d}:{seconds:02d}"
        
    def get_tempo(self) -> int:
        """Get current tempo in BPM"""
        return self.current_file.tempo if self.current_file else 120
        
    def _playback_loop(self):
        """Main playback loop running in separate thread"""
        start_time = time.time()
        last_position = self.current_position
        
        while not self.stop_event.is_set() and self.current_file:
            if self.is_playing and not self.is_paused:
                current_time = time.time()
                elapsed = current_time - start_time
                self.current_position = last_position + elapsed
                
                # Check if we've reached the end of the file
                if self.current_position >= self.current_file.total_duration:
                    self.stop()
                    break
                    
                # Update notes display based on current position
                events = self.current_file.get_events_at_time(self.current_position)
                if events:
                    # Show the most recent event
                    _, text = events[-1]
                    self.current_notes = text
                    if self.on_notes_change:
                        self.on_notes_change(self.current_notes)
                        
                # Notify position change
                if self.on_position_change:
                    self.on_position_change(self.current_position)
                    
                # TODO: Send actual MIDI events to UART based on current position
                # This would involve processing the MIDI events and sending
                # them at the correct timing
                
            elif self.is_paused:
                # Update start time to account for pause
                start_time = time.time()
                last_position = self.current_position
                
            time.sleep(0.01)  # 10ms resolution
            
    def _send_all_notes_off(self):
        """Send MIDI All Notes Off message on all channels"""
        for channel in range(16):
            # Control Change: All Notes Off (CC 123)
            midi_msg = bytes([0xB0 + channel, 123, 0])
            self.uart_output.send_midi_bytes(midi_msg)
            
    def __del__(self):
        """Cleanup when object is destroyed"""
        self.stop()
        self.uart_output.disconnect()