#!/usr/bin/env python3

import tkinter as tk
from tkinter import ttk, font
import threading
from typing import Optional, List, Callable
from pathlib import Path


class TouchscreenDisplay:
    def __init__(self, width=800, height=480, fullscreen=True):
        """Initialize touchscreen display for Raspberry Pi"""
        self.width = width
        self.height = height
        self.fullscreen = fullscreen
        
        # Callbacks for touch events
        self.on_setlist_select: Optional[Callable[[str], None]] = None
        
        # Current state
        self.current_setlist_name = "No Setlist"
        self.current_set_name = "No Set"
        self.current_song = None
        self.current_position = "00:00"
        self.current_notes = ""
        self.current_state = "stopped"
        self.available_setlists = []
        
        # Initialize GUI
        self.root = None
        self.setup_gui()
        
    def setup_gui(self):
        """Setup the main GUI window"""
        self.root = tk.Tk()
        self.root.title("Band in a Box")
        self.root.geometry(f"{self.width}x{self.height}")
        
        if self.fullscreen:
            self.root.attributes('-fullscreen', True)
            # Allow escape to exit fullscreen for development
            self.root.bind('<Escape>', lambda e: self.root.attributes('-fullscreen', False))
        
        # Configure for touch-friendly interface
        self.root.configure(bg='black')
        
        # Setup fonts
        self.font_large = font.Font(family="Helvetica", size=24, weight="bold")
        self.font_medium = font.Font(family="Helvetica", size=16, weight="bold")
        self.font_small = font.Font(family="Helvetica", size=14)
        self.font_tiny = font.Font(family="Helvetica", size=12)
        
        self.create_widgets()
        
    def create_widgets(self):
        """Create the main interface widgets"""
        # Main container
        self.main_frame = tk.Frame(self.root, bg='black')
        self.main_frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Create layout: left panel for song info, right panel for setlist
        self.create_song_panel()
        self.create_setlist_panel()
        
    def create_song_panel(self):
        """Create the left panel with current song information"""
        # Song info panel (left side, 60% width)
        self.song_frame = tk.Frame(self.main_frame, bg='black', width=int(self.width * 0.6))
        self.song_frame.pack(side='left', fill='both', expand=True, padx=(0, 10))
        self.song_frame.pack_propagate(False)
        
        # Setlist and Set name (top)
        self.setlist_label = tk.Label(
            self.song_frame, 
            text="No Setlist / No Set",
            font=self.font_small,
            fg='gray',
            bg='black',
            anchor='w'
        )
        self.setlist_label.pack(fill='x', pady=(0, 10))
        
        # Song title (large)
        self.song_title_label = tk.Label(
            self.song_frame,
            text="No Song Selected",
            font=self.font_large,
            fg='white',
            bg='black',
            anchor='w',
            wraplength=int(self.width * 0.55)
        )
        self.song_title_label.pack(fill='x', pady=(0, 5))
        
        # Artist
        self.artist_label = tk.Label(
            self.song_frame,
            text="",
            font=self.font_medium,
            fg='lightblue',
            bg='black',
            anchor='w',
            wraplength=int(self.width * 0.55)
        )
        self.artist_label.pack(fill='x', pady=(0, 15))
        
        # Key and Tempo frame
        self.key_tempo_frame = tk.Frame(self.song_frame, bg='black')
        self.key_tempo_frame.pack(fill='x', pady=(0, 10))
        
        self.key_label = tk.Label(
            self.key_tempo_frame,
            text="Key: -",
            font=self.font_small,
            fg='yellow',
            bg='black'
        )
        self.key_label.pack(side='left', padx=(0, 20))
        
        self.tempo_label = tk.Label(
            self.key_tempo_frame,
            text="Tempo: - BPM",
            font=self.font_small,
            fg='yellow',
            bg='black'
        )
        self.tempo_label.pack(side='left')
        
        # Progress bar frame
        self.progress_frame = tk.Frame(self.song_frame, bg='black')
        self.progress_frame.pack(fill='x', pady=(0, 10))
        
        # Time labels
        self.time_frame = tk.Frame(self.progress_frame, bg='black')
        self.time_frame.pack(fill='x', pady=(0, 5))
        
        self.position_label = tk.Label(
            self.time_frame,
            text="00:00",
            font=self.font_small,
            fg='white',
            bg='black'
        )
        self.position_label.pack(side='left')
        
        self.duration_label = tk.Label(
            self.time_frame,
            text="/ --:--",
            font=self.font_small,
            fg='gray',
            bg='black'
        )
        self.duration_label.pack(side='left', padx=(5, 0))
        
        # State indicator
        self.state_label = tk.Label(
            self.time_frame,
            text="STOPPED",
            font=self.font_small,
            fg='red',
            bg='black'
        )
        self.state_label.pack(side='right')
        
        # Progress bar
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(
            self.progress_frame,
            variable=self.progress_var,
            maximum=100,
            length=int(self.width * 0.55),
            mode='determinate'
        )
        self.progress_bar.pack(fill='x')
        
        # Notes section
        self.notes_label = tk.Label(
            self.song_frame,
            text="",
            font=self.font_small,
            fg='orange',
            bg='black',
            anchor='w',
            justify='left',
            wraplength=int(self.width * 0.55)
        )
        self.notes_label.pack(fill='x', pady=(15, 0))
        
    def create_setlist_panel(self):
        """Create the right panel with setlist selection"""
        # Setlist panel (right side, 40% width)
        self.setlist_panel = tk.Frame(self.main_frame, bg='black', width=int(self.width * 0.4))
        self.setlist_panel.pack(side='right', fill='both', expand=False)
        self.setlist_panel.pack_propagate(False)
        
        # Setlist selection header
        setlist_header = tk.Label(
            self.setlist_panel,
            text="Setlists",
            font=self.font_medium,
            fg='white',
            bg='black'
        )
        setlist_header.pack(pady=(0, 10))
        
        # Setlist listbox with scrollbar
        listbox_frame = tk.Frame(self.setlist_panel, bg='black')
        listbox_frame.pack(fill='both', expand=True)
        
        # Scrollbar
        scrollbar = tk.Scrollbar(listbox_frame, bg='gray')
        scrollbar.pack(side='right', fill='y')
        
        # Listbox for setlists
        self.setlist_listbox = tk.Listbox(
            listbox_frame,
            font=self.font_small,
            bg='gray20',
            fg='white',
            selectbackground='blue',
            activestyle='dotbox',
            yscrollcommand=scrollbar.set,
            height=20
        )
        self.setlist_listbox.pack(side='left', fill='both', expand=True)
        scrollbar.config(command=self.setlist_listbox.yview)
        
        # Bind selection event
        self.setlist_listbox.bind('<Button-1>', self.on_setlist_click)
        self.setlist_listbox.bind('<Double-Button-1>', self.on_setlist_double_click)
        
        # Load setlist button
        load_button = tk.Button(
            self.setlist_panel,
            text="Load Selected Setlist",
            font=self.font_small,
            bg='darkblue',
            fg='white',
            activebackground='blue',
            activeforeground='white',
            command=self.load_selected_setlist,
            height=2
        )
        load_button.pack(pady=(10, 0), fill='x')
        
    def on_setlist_click(self, event):
        """Handle setlist selection"""
        selection = self.setlist_listbox.curselection()
        if selection:
            index = selection[0]
            setlist_name = self.setlist_listbox.get(index)
            # Highlight the selection but don't load yet
            
    def on_setlist_double_click(self, event):
        """Handle double-click to load setlist"""
        self.load_selected_setlist()
        
    def load_selected_setlist(self):
        """Load the currently selected setlist"""
        selection = self.setlist_listbox.curselection()
        if selection and self.on_setlist_select:
            index = selection[0]
            setlist_name = self.setlist_listbox.get(index)
            self.on_setlist_select(setlist_name)
            
    def update_setlists(self, setlists: List[str]):
        """Update the available setlists"""
        self.available_setlists = setlists
        
        # Clear and repopulate listbox
        self.setlist_listbox.delete(0, tk.END)
        for setlist in setlists:
            self.setlist_listbox.insert(tk.END, setlist)
            
    def update(self, setlist_name: str, set_name: str, song, 
              position: str, notes: str, state: str):
        """Update display with current information"""
        if not self.root:
            return
            
        # Store current state
        self.current_setlist_name = setlist_name
        self.current_set_name = set_name
        self.current_song = song
        self.current_position = position
        self.current_notes = notes
        self.current_state = state
        
        # Update GUI elements
        self.root.after(0, self._update_gui)
        
    def _update_gui(self):
        """Update GUI elements (must be called from main thread)"""
        # Update setlist/set info
        setlist_info = f"{self.current_setlist_name} / {self.current_set_name}"
        self.setlist_label.config(text=setlist_info)
        
        if self.current_song:
            # Update song information
            self.song_title_label.config(text=self.current_song.title, fg='white')
            self.artist_label.config(text=f"by {self.current_song.artist}" if self.current_song.artist else "")
            
            # Update key and tempo
            self.key_label.config(text=f"Key: {self.current_song.key}" if self.current_song.key else "Key: -")
            tempo_text = f"Tempo: {self.current_song.tempo} BPM" if self.current_song.tempo else "Tempo: - BPM"
            self.tempo_label.config(text=tempo_text)
            
            # Update time and progress
            duration_str = self.current_song.format_duration() if self.current_song else "--:--"
            self.position_label.config(text=self.current_position)
            self.duration_label.config(text=f"/ {duration_str}")
            
            # Update progress bar
            if self.current_song and self.current_song.duration:
                try:
                    # Parse position (mm:ss) to seconds
                    pos_parts = self.current_position.split(':')
                    if len(pos_parts) == 2:
                        current_seconds = int(pos_parts[0]) * 60 + int(pos_parts[1])
                        progress_percent = (current_seconds / self.current_song.duration) * 100
                        self.progress_var.set(min(progress_percent, 100))
                    else:
                        self.progress_var.set(0)
                except (ValueError, AttributeError):
                    self.progress_var.set(0)
            else:
                self.progress_var.set(0)
                
        else:
            # No song selected
            self.song_title_label.config(text="No Song Selected", fg='gray')
            self.artist_label.config(text="")
            self.key_label.config(text="Key: -")
            self.tempo_label.config(text="Tempo: - BPM")
            self.position_label.config(text="00:00")
            self.duration_label.config(text="/ --:--")
            self.progress_var.set(0)
            
        # Update state with color coding
        state_colors = {
            'playing': 'green',
            'paused': 'yellow',
            'stopped': 'red'
        }
        state_color = state_colors.get(self.current_state.lower(), 'gray')
        self.state_label.config(text=self.current_state.upper(), fg=state_color)
        
        # Update notes
        notes_text = self.current_notes
        if self.current_song and self.current_song.notes and not notes_text:
            notes_text = self.current_song.notes
        self.notes_label.config(text=notes_text)
        
    def show_message(self, message: str, duration: float = 2.0):
        """Show a temporary message"""
        if not self.root:
            print(f"Message: {message}")
            return
            
        # Create a popup message
        popup = tk.Toplevel(self.root)
        popup.title("Message")
        popup.geometry("400x150")
        popup.configure(bg='black')
        popup.transient(self.root)
        popup.grab_set()
        
        # Center the popup
        popup.geometry(f"+{(self.width-400)//2}+{(self.height-150)//2}")
        
        # Message label
        msg_label = tk.Label(
            popup,
            text=message,
            font=self.font_medium,
            fg='white',
            bg='black',
            wraplength=350,
            justify='center'
        )
        msg_label.pack(expand=True)
        
        # Auto-close after duration
        self.root.after(int(duration * 1000), popup.destroy)
        
    def run(self):
        """Start the GUI main loop"""
        if self.root:
            self.root.mainloop()
            
    def destroy(self):
        """Clean up the GUI"""
        if self.root:
            self.root.quit()
            self.root.destroy()
            self.root = None