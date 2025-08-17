#!/usr/bin/env python3

import os
import json
import shutil
import subprocess
from pathlib import Path
from sd_card_manager import SDCardManager


def create_sample_setlist():
    """Create a sample setlist file"""
    sample_setlist = {
        "name": "Sample Rock Show",
        "sets": [
            {
                "name": "Opening Set",
                "songs": [
                    {
                        "title": "Welcome Song",
                        "artist": "Sample Band", 
                        "midi_file": "welcome.mid",
                        "duration": 180,
                        "key": "C Major",
                        "tempo": 120,
                        "notes": "High energy opener"
                    },
                    {
                        "title": "Crowd Favorite",
                        "artist": "Popular Artist",
                        "midi_file": "crowd_favorite.mid", 
                        "duration": 240,
                        "key": "G Major",
                        "tempo": 128,
                        "notes": "Get the audience singing along"
                    }
                ]
            },
            {
                "name": "Main Set",
                "songs": [
                    {
                        "title": "Epic Ballad",
                        "artist": "Famous Group",
                        "midi_file": "epic_ballad.mid",
                        "duration": 320,
                        "key": "D Minor",
                        "tempo": 72,
                        "notes": "Emotional peak of the show"
                    }
                ]
            }
        ]
    }
    
    return sample_setlist


def check_sd_card_status():
    """Check if music SD card is available and show status"""
    sd_manager = SDCardManager()
    
    print("Checking music SD card status...")
    
    if not sd_manager.detect_sd_card():
        print("❌ No secondary SD card detected")
        print("\nTo add a music SD card:")
        print("1. Insert SD card into SPI SD card module")
        print("2. Connect module to Raspberry Pi:")
        print("   VCC → 3.3V (Pin 1)")
        print("   GND → Ground (Pin 6)")
        print("   MISO → GPIO 9 (Pin 21)")
        print("   MOSI → GPIO 10 (Pin 19)")
        print("   SCK → GPIO 11 (Pin 23)")
        print("   CS → GPIO 8 (Pin 24)")
        print("3. Run this script again")
        return False
        
    if not sd_manager.mount_sd_card():
        print("❌ SD card detected but cannot mount")
        print("The SD card may need to be formatted")
        return False
        
    print("✅ Music SD card mounted successfully")
    
    # Show SD card info
    health = sd_manager.check_sd_card_health()
    if health.get("status") == "healthy":
        print(f"📊 Space: {health['used_space']} used / {health['total_space']} total")
        print(f"📈 Usage: {health['usage_percent']}")
    
    return True


def setup_sd_card_structure():
    """Set up directory structure on music SD card"""
    sd_manager = SDCardManager()
    
    if not sd_manager.is_mounted:
        if not sd_manager.mount_sd_card():
            print("❌ Cannot access music SD card")
            return False
            
    print("Creating directory structure...")
    
    if not sd_manager.create_directory_structure():
        print("❌ Failed to create directories")
        return False
        
    # Create sample setlist
    setlists_dir = sd_manager.get_setlists_path()
    sample_file = setlists_dir / "sample_show.json"
    
    if not sample_file.exists():
        print("Creating sample setlist...")
        sample_data = create_sample_setlist()
        with open(sample_file, 'w') as f:
            json.dump(sample_data, f, indent=2)
        print(f"✅ Created: {sample_file}")
    
    # Create README files
    create_readme_files(sd_manager)
    
    print("✅ SD card structure ready")
    return True


def create_readme_files(sd_manager):
    """Create helpful README files on the SD card"""
    
    # Setlists README
    setlists_readme = sd_manager.get_setlists_path() / "README.md"
    setlists_content = """# Setlists Directory

Place your setlist JSON files here. Each file represents one show/concert.

## Format:
```json
{
  "name": "Show Name",
  "sets": [
    {
      "name": "Set 1", 
      "songs": [
        {
          "title": "Song Title",
          "artist": "Artist Name",
          "midi_file": "filename.mid",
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

## Notes:
- Duration is in seconds
- MIDI files should be placed in the `/midi` directory
- Use relative paths like "filename.mid" (not "midi/filename.mid")
"""
    
    with open(setlists_readme, 'w') as f:
        f.write(setlists_content)
        
    # MIDI README
    midi_readme = sd_manager.get_midi_path() / "README.md"
    midi_content = """# MIDI Files Directory

Place your MIDI files (.mid) here.

## Guidelines:
- Use standard MIDI format
- Keep filenames simple (no spaces, special characters)
- Recommended: artist_song.mid or song_title.mid
- Test files before performance

## File Organization:
You can organize files in subdirectories if needed:
- artist_name/song.mid
- genre/song.mid
- year/song.mid

Reference them in setlists using the full path:
"midi_file": "artist_name/song.mid"
"""
    
    with open(midi_readme, 'w') as f:
        f.write(midi_content)


def list_sd_card_contents():
    """List contents of music SD card"""
    sd_manager = SDCardManager()
    
    if not sd_manager.is_mounted:
        if not sd_manager.mount_sd_card():
            print("❌ Cannot access music SD card")
            return
            
    print("\n📁 Music SD Card Contents:")
    print("=" * 50)
    
    # List setlists
    setlists = sd_manager.get_available_setlists()
    print(f"\n🎵 Setlists ({len(setlists)}):")
    for setlist in setlists:
        print(f"  • {setlist}")
        
    # List MIDI files
    midi_dir = sd_manager.get_midi_path()
    if midi_dir.exists():
        midi_files = list(midi_dir.glob("**/*.mid"))
        print(f"\n🎼 MIDI Files ({len(midi_files)}):")
        for midi_file in sorted(midi_files):
            rel_path = midi_file.relative_to(midi_dir)
            size_kb = midi_file.stat().st_size // 1024
            print(f"  • {rel_path} ({size_kb} KB)")
    
    print("=" * 50)


def copy_local_files():
    """Copy local setlists and MIDI files to SD card"""
    sd_manager = SDCardManager()
    
    if not sd_manager.is_mounted:
        if not sd_manager.mount_sd_card():
            print("❌ Cannot access music SD card")
            return
            
    # Copy local setlists if they exist
    local_setlists = Path("setlists")
    if local_setlists.exists():
        print("Copying local setlists to SD card...")
        for setlist_file in local_setlists.glob("*.json"):
            dest = sd_manager.get_setlists_path() / setlist_file.name
            shutil.copy2(setlist_file, dest)
            print(f"  Copied: {setlist_file.name}")
            
    # Copy local MIDI files if they exist
    local_midi = Path("midi")
    if local_midi.exists():
        print("Copying local MIDI files to SD card...")
        for midi_file in local_midi.glob("**/*.mid"):
            rel_path = midi_file.relative_to(local_midi)
            dest = sd_manager.get_midi_path() / rel_path
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(midi_file, dest)
            print(f"  Copied: {rel_path}")


def main():
    """Main function"""
    print("🎵 Music SD Card Preparation Tool")
    print("=" * 40)
    
    while True:
        print("\nOptions:")
        print("1. Check SD card status")
        print("2. Setup SD card structure")
        print("3. List SD card contents")
        print("4. Copy local files to SD card")
        print("5. Exit")
        
        choice = input("\nSelect option (1-5): ").strip()
        
        if choice == "1":
            check_sd_card_status()
        elif choice == "2":
            setup_sd_card_structure()
        elif choice == "3":
            list_sd_card_contents()
        elif choice == "4":
            copy_local_files()
        elif choice == "5":
            print("Goodbye!")
            break
        else:
            print("Invalid option")


if __name__ == "__main__":
    main()