"""CLI menu rendering helpers."""


def print_menu(language_mode='en'):
    """Print the main CLI menu."""
    print("\n" + "=" * 60)
    print("Meeting AI - Real-time Meeting Transcription")
    print("=" * 60)
    print("1. Start recording meeting")
    print("2. List audio devices")
    print(f"3. Set transcription language (current: {language_mode})")
    print("4. Run scripts")
    print("5. Run all tests")
    print("6. Exit or Back to main menu")
    print("=" * 60)

