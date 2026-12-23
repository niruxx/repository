"""Use GTK 4.18's shortcut window with the same groups and accelerators."""
from pathlib import Path

def replace(path, *edits):
    file = Path(path)
    text = file.read_text()
    for old, new in edits:
        if old not in text:
            raise ValueError(f'Unexpected upstream {path}')
        text = text.replace(old, new)
    file.write_text(text)

replace('Cargo.toml', ('"v1_8"', '"v1_7"'))
replace('data/ui/shortcuts.blp',
        ('Adw.ShortcutsDialog shortcuts_dialog {', 'ShortcutsWindow shortcuts_dialog {\n  ShortcutsSection {'),
        ('Adw.ShortcutsSection', 'ShortcutsGroup'),
        ('Adw.ShortcutsItem', 'ShortcutsShortcut'))
with Path('data/ui/shortcuts.blp').open('a') as stream:
    stream.write('}\n')
replace('src/application.rs',
        ('adw::ShortcutsDialog', 'gtk::ShortcutsWindow'),
        ('dialog.present(self.active_window().as_ref());\n    }\n}',
         'dialog.set_transient_for(self.active_window().as_ref());\n        dialog.present();\n    }\n}'))
