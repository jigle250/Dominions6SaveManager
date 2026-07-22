# Dominions 6 Save Manager

<div align="center">
  <img src="screenshots/saveman.png">
</div>

A save manager for Illwinter's [Dominions 6](https://www.illwinter.com/dom6/). Dominions is rather infamous for being esoteric and having many interactions and Illwinter doesn't have anything to
support copying or even renaming saves in-game, at most you can delete the saves and sort by name or date. This results in having to manually copy saves to test interactions and possibly generating
multiple new saves to attempt certain strategies.

## Main Features

- **Manage Saves**
    - Copy and Delete saves within a single interface
    - Organize the saves through renaming or simply writing a brief note
    - Open the save directory for directly importing other saves

## Screenshots
<div align="center">
<img src ="screenshots/main_screen.png" alt="Main interface" width="80%"style="margin-bottom: 20px; border-radius: 10px;">
<img src ="screenshots/copy_save.png" alt="Copy save dialog box" width="80%" style="margin-bottom: 20px; border-radius: 10px;">
<img src ="screenshots/edit_name.png" alt="Text box for editing name" width="80%" style="margin-bottom: 20px; border-radius: 10px;">
<img src ="screenshots/edit_note.png" alt="Text box for editing note" width="80%" style="margin-bottom: 20px; border-radius: 10px;">
</div>

## Installation

### Simple Installation
1. **Download** the latest release `DominionsSaveManager.exe` from the [releases](https://github.com/jigle250/Dominions6SaveManager/releases) page.
2.  **Run** the executable

### Source Code
1. **Clone** this repository
   ```bash
   git clone https://github.com/jigle250/Dominions6SaveManager.git
   cd Dominions6SaveManager
   ```

2. **Install** dependencies
   ```bash
   pip install -r requirements.txt
   ```

3. **Run** the application
   ```bash
   python saveman.py
   ```
4. **Generate** the exe with any optional flags

    For Windows:
    ```bash
    pyinstaller ^
    --icon="saveman.ico" ^
    --add-data "saveman.ico;." ^
    --add-data "style.xml;."  ^
    saveman.py
    ```

    For Linux:
    ```bash
    pyinstaller \
    --add-data "saveman.ico;." \
    --add-data "style.xml;."  \
    saveman.py
    ```

## How To Use

### Copying Saves
1. Launch the App
2. Click or select the save you want to copy on the table
3. Click "Copy Save" or press `Ctrl + C`
4. If the save is not renamed, it will default to adding `_copy` to the end

### Deleting Saves
1. Launch the App
2. Click or select the save you want to delete on the table
3. Click "Delete Save" or press the `Delete` key.

### Editing Name or Note
1. Launch the App
2. Double click or press `F2` when the save you want to edit is highlighted in the table
3. Press enter or click outside the text box to confirm

### Shortcuts
- `Ctrl + C` copies the save
- `Delete` key deletes the save
- `F2` will open the text box to allow for editing
- `Arrow keys` navigate the table and the dialog boxes
- The letters `Y` and `N` can also be used for the dialog boxes, case does not matter.

## Addendum
- Note that Dominions will **NOT** register any save that contains spaces in the name. If you don't want a save to show up in-game you can add a space. " LA_Py thium" "LA Pythium" will not register according to the game.
- You can run this in game, but if you don't hit save and exit, it won't save any actions made during the turn. For the actions to be properly saved into the file save and exit must be hit BEFORE you copy the save.

## Directories

- **Windows:** The notes.json is located in `%LOCALAPPDATA%\DominionsSaveManager`
- **Linux:** notes.json will be located in `~/.local/share/DominionsSaveManager`
- The Dominions 6 save directory is located in `%APPDATA%\Dominions6`

## Dependencies

- **PyQt6:** For the UI framework
