import os
from pathlib import Path
import platform
import subprocess
import sys
import shutil
import json

from PyQt6.QtCore import QFile, QTextStream, QThread, QTimer, Qt
from PyQt6.QtGui import QAction, QIcon, QKeySequence
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QHeaderView,
    QInputDialog,
    QLabel,
    QMainWindow,
    QMenu,
    QMessageBox,
    QTableWidget,
    QToolButton,
    QTableWidgetItem,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

def app_path(): #get application path for icon 
    if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
        return sys._MEIPASS #if running as exe
    else:
        return os.path.dirname(os.path.abspath(__file__)) #if script
    
if sys.platform == "win32": #set taskbar
    try:
        import ctypes
        app_id = 'illwinter.dominions6saveman'
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(app_id)
    except Exception as e:
        print(f"Couldn't set windows app ID: {e}")

ICON_PATH = os.path.join(app_path(), "saveman.ico")
STYLE_PATH = os.path.join(app_path(), "style.xml")

class MainWindow(QMainWindow):
    def __init__(self, save_dir, appdata_dir, notes_dir):
        super().__init__()
        self.save_dir = save_dir
        self.appdata_dir = appdata_dir
        self.notes_dir = notes_dir
        self.set_path()
        self.selected_save = None
        self.notes = None

        if os.path.exists(ICON_PATH):
            app_icon = QIcon(ICON_PATH)
            self.setWindowIcon(app_icon)
            print(f"Set application icon from {ICON_PATH}")
        else:
            print(f"Warning: Icon file not found at {ICON_PATH}")

        self.setWindowTitle("Dominions Save Manager")

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        self.layout = QVBoxLayout(central_widget)

        self.setMinimumSize(500, 500)
        self.notes = self.load_notes()
        self.set_styling()
        self.set_ui()
        self.read_saves()
        self.save_table.itemSelectionChanged.connect(self.on_save_select)
        self.save_table.itemChanged.connect(self.on_item_changed)
    
    def createPopupMenu(self): #override QMainWindow function to prevent rightclick -> close toolbar softlocking access to buttons
        return None
        
    def set_path(self):
        system = platform.system()

        #get dominions 6 save dir and local appdata
        try:
            if system == "Windows":
                appdata_env = os.getenv('APPDATA')
                local_appdata = os.getenv('LOCALAPPDATA')

                if not appdata_env: #if APPDATA is not set
                    appdata_path = Path.home() / 'Appdata' / 'Roaming'
                    print("APPDATA not found, using backup:", appdata_path)
                else:
                    appdata_path = Path(appdata_env)

                if not local_appdata:
                    local_appdata = Path.home() / 'Appdata' / 'Local'
                    print("Local Appdata not found, using backup:", local_appdata)
                else:
                    local_appdata = Path(local_appdata)
            
                self.save_dir = appdata_path / 'Dominions6' / 'savedgames'
                self.appdata_dir = local_appdata/ 'DominionsSaveManager'

            elif system == "Linux":
                #saves default to DOM5_CONF/savedgames as per manual for dom 5, so assume same for dom 6
                self.save_dir  = Path.home() / ".dominions6" / "savedgames"
                self.appdata_dir = Path.home() / ".local" / "share" / "DominionsSaveManager"

            #create directories if they dont exist
            self.save_dir.mkdir(parents=True, exist_ok=True)
            self.appdata_dir.mkdir(parents=True, exist_ok=True)

        except Exception as e:
            print(f"Error setting paths: {e}")

    def read_saves(self):
        #flash the button if chosen
        widget_flash = self.toolbar.widgetForAction(self.toolbar_refresh)
        if widget_flash:
            widget_flash.setDown(True)
            QApplication.processEvents()
            QThread.msleep(50)
            widget_flash.setDown(False)

        QApplication.processEvents()

        # Clear rows and widgets 
        self.save_table.blockSignals(True)

        self.save_table.setRowCount(0)
        self.save_table.clearContents()

        try:
            save_list = []

            for folder in self.save_dir.iterdir():
                if folder.is_dir():
                    if folder.name == "newlords":
                        #newlords is not a save directory
                        continue
                    save_list.append(folder)
                
        except Exception as e:
            print(f"Error reading saves: {e}")
            self.save_table.blockSignals(False)
            return

        #sort saves by name
        save_list.sort(key=lambda p: p.name.lower(), reverse=True)

        for saves in save_list:
            row = self.save_table.rowCount()
            self.save_table.insertRow(row)

            #save name column
            save_item = QTableWidgetItem(saves.name)
            save_item.setData(Qt.ItemDataRole.UserRole, saves)
            self.save_table.setItem(row, 0, save_item)

            #notes column
            note_text = self.notes.get(saves.name, "")
            note_item = QTableWidgetItem(note_text)

            #store save name
            note_item.setData(Qt.ItemDataRole.UserRole, saves.name)

            self.save_table.setItem(row, 1, note_item)

        #Status bar for visual feedback on hitting refresh/F5 or loading in
        QTimer.singleShot(1500, lambda:
            self.statusBar().showMessage(
            f"Refreshing save list...",
            2000
            )        
        )
        #stretch name column to show full name, make sure notes fills rest of screen
        self.save_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.save_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)

        self.save_table.blockSignals(False)

    def on_item_changed(self, item):
        if not item:
            QMessageBox.warning(
                self,
                "Edit Save",
                "No save selected."
            )
            return
        
        self.save_table.blockSignals(True)

        if item.column() == 0:
            self.on_rename(item)
        else:
            self.on_note_change(item)

        self.save_table.blockSignals(False)

    #------ BUTTON FUNCTIONS ------

    def copy_save(self):
        #flash the button if chosen
        widget_flash = self.toolbar.widgetForAction(self.toolbar_copy)
        if widget_flash:
            widget_flash.setDown(True)
            QApplication.processEvents()
            QThread.msleep(50)
            widget_flash.setDown(False)

        if not self.selected_save:
            QMessageBox.warning(
                self, 
                "Copy Save", 
                "No save selected."
            )
            return
        try:
            reply = QMessageBox.question(
                self,
                "Rename Save",
                "Would you like to copy this save?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )

            if reply == QMessageBox.StandardButton.No:
                return

            reply = QMessageBox.question(
                self,
                "Rename Save",
                "Would you like to rename the save?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )

            if reply == QMessageBox.StandardButton.Yes:
                new_name, ok = QInputDialog.getText(
                    self, 
                    "Rename Save", 
                    "Enter new name:"
                    )
                if not ok or not new_name:
                    return
            else:
                new_name = f"{self.selected_save.name}_copy"
            
            new_path = self.selected_save.parent / new_name

            while new_path.exists():
                new_name += "_copy"
                new_path = self.selected_save.parent / new_name

            shutil.copytree(self.selected_save, new_path)

            #copy note from old save to fresh copy
            if self.selected_save.name in self.notes:
                self.notes[new_name] = self.notes[self.selected_save.name]
                self.save_note()

            self.statusBar().showMessage(
                f"Copied '{self.selected_save.name}'"
            )
            self.read_saves()

        except Exception as e:
            print(f"Error copying saves: {e}")
    
    def delete_save(self):
        #flash the button if chosen
        widget_flash = self.toolbar.widgetForAction(self.toolbar_delete)
        if widget_flash:
            widget_flash.setDown(True)
            QApplication.processEvents()
            QThread.msleep(50)
            widget_flash.setDown(False)

        if not self.selected_save:
            QMessageBox.warning(self, "Delete save", "No Save selected.")
            return
        try:
            confirm = QMessageBox.question(
                self,
                "Delete Save",
                "Are you sure you want to delete this save?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )

            if confirm == QMessageBox.StandardButton.Yes:
                if self.selected_save.name in self.notes:
                    del self.notes[self.selected_save.name]
                    self.save_note()
                shutil.rmtree(self.selected_save)
                self.statusBar().showMessage(
                    f"Deleted '{self.selected_save.name}'"
                )
            else:
                return

        except Exception as e:
            print(f"Error deleting save: {e}")

        self.read_saves()
    
    def open_file_dir(self):
        #path to absolute path for native os
        try:
            path = Path(self.save_dir).resolve()

            if not path.is_dir():
                print(f"{path} is not a valid directory")
                return

            curr_os = platform.system()

            if curr_os == "Windows":
                #open in file explorer
                os.startfile(str(path))
            elif curr_os == "Linux":
                #open in default file manager
                subprocess.run(["xdg-open", str(path)])
            else:
                print(f"Unsupported OS: {curr_os}")

        except Exception as e:
            print(f"Error opening directory{e}")
    
    def open_appd_dir(self):
        #path to absolute path for native os
        try:
            path = Path(self.appdata_dir).resolve()

            if not path.is_dir():
                print(f"{path} is not a valid directory")
                return

            curr_os = platform.system()

            if curr_os == "Windows":
                #open in file explorer
                os.startfile(str(path))
            elif curr_os == "Linux":
                #open in default file manager
                subprocess.run(["xdg-open", str(path)])
            else:
                print(f"Unsupported OS: {curr_os}")

        except Exception as e:
            print(f"Error opening directory{e}")
    
    def on_save_select(self):
        row = self.save_table.currentRow()

        if row < 0:
            self.selected_save = None
            return
        
        save_item = self.save_table.item(row, 0)
        self.selected_save = save_item.data(Qt.ItemDataRole.UserRole)
        
    def on_rename(self, item):
        try:
            old_path = item.data(Qt.ItemDataRole.UserRole)

            if old_path is None:
                return
        
            new_name = item.text().strip()
            if not new_name:
                item.setText(old_path.name)
                return
            
            old_name = old_path.name
            new_path = old_path.parent / new_name

            if new_path == old_path:
                return
            
            if new_path.exists():
                QMessageBox.warning(
                    self,
                    "Rename failed.",
                    "A save with the same name already exists"
                )
                self.save_table.blockSignals(True)
                item.setText(old_path.name)
                self.save_table.blockSignals(False)
                return
            
            old_path.rename(new_path)

            item.setData(Qt.ItemDataRole.UserRole, new_path)

            #move note to new key in json
            if old_path.name in self.notes:
                self.notes[new_name] = self.notes.pop(old_path.name)
                self.save_note()
            
            note_item = self.save_table.item(item.row(), 1)

            if note_item:
                note_item.setData(Qt.ItemDataRole.UserRole, new_name)

        except Exception as e:
            print(f"Error renaming save: {e}")
            item.setText(old_path.name)

        self.statusBar().showMessage(
            f"Changed to {new_name} from {old_name}"
        )
    
    #-------- NOTES--------

    def load_notes(self):
        notes_file = self.appdata_dir / "notes.json"

        if os.path.exists(notes_file):
            try:
                with open(notes_file, 'r')as f:
                    return json.load(f)
            except Exception as e:
                print(f"Error opening notes.json {e}")
                return {}
        else: #make notes.json
            try:
                with open(notes_file, 'w')as f:
                    json.dump({}, f)
            except Exception as e:
                print(f"Error creating notes.json {e}")
                return {}

    def save_note(self):
        notes_file = self.appdata_dir / "notes.json"

        try:
            with open(notes_file, 'w') as f:
                json.dump(self.notes, f, indent=4)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to save notes: {e}")

    def on_note_change(self, item):
        try:
            if item.column() != 1:
                return
        
            save_name = item.data(Qt.ItemDataRole.UserRole)
            if save_name is None:
                return
            
            self.notes[save_name] = item.text().strip()
            self.save_note()

        except Exception as e:
            print(f"Error updating notes.json: {e}")

    def set_ui(self):
        #table
        save_table_label = QLabel("Saved Games")

        self.save_table = QTableWidget()
        self.desc_table = QTableWidget()

        # --- Columns: Saves and Notes ---
        self.save_table.setColumnCount(2)
        self.save_table.setHorizontalHeaderLabels(["Saves", "Notes"])
        #resizable by users
        self.save_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        #set min size
        self.save_table.horizontalHeader().resizeSection(0, 100) #saves
        self.save_table.horizontalHeader().resizeSection(1, 200) #notes
        self.save_table.horizontalHeader().setStretchLastSection(True)

        #selects the entire row, and can double click to edit files
        self.save_table.horizontalHeader().setSectionsMovable(True)
        self.save_table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
            )
        self.save_table.setEditTriggers(
            QAbstractItemView.EditTrigger.DoubleClicked
            | QAbstractItemView.EditTrigger.EditKeyPressed
            )

        self.layout.addWidget(save_table_label)
        self.layout.addWidget(self.save_table)

        # --- Toolbar ---
        self.toolbar = QToolBar("Toolbar")
        self.addToolBar(self.toolbar)
        self.toolbar.setMovable(False)
        self.toolbar.setFloatable(False)
        self.toolbar.setAllowedAreas(Qt.ToolBarArea.TopToolBarArea)
        self.toolbar_refresh = QAction("Refresh", self)
        self.toolbar_refresh.setShortcut(QKeySequence("F5"))
        self.toolbar_copy = QAction("Copy Save", self)
        self.toolbar_copy.setShortcut(QKeySequence("Ctrl+C"))
        self.toolbar_delete = QAction("Delete Save", self)
        self.toolbar_delete.setShortcut(QKeySequence("Delete"))

        # --- Drop Down Menu ---
        toolbar_open_dir = QToolButton()
        toolbar_open_dir.setText("Open Directory")

        toolbar_dir_menu = QMenu()

        save_dir_action = toolbar_dir_menu.addAction("Open Save Directory")
        appdata_dir_action = toolbar_dir_menu.addAction("Open Appdata Directory")

        save_dir_action.triggered.connect(self.open_file_dir)
        appdata_dir_action.triggered.connect(self.open_appd_dir)

        toolbar_open_dir.setMenu(toolbar_dir_menu)

        toolbar_open_dir.setDefaultAction(save_dir_action)

        toolbar_open_dir.setPopupMode(
            QToolButton.ToolButtonPopupMode.MenuButtonPopup
        )

        # --- Set Menu Buttons ---
        self.toolbar.addAction(self.toolbar_refresh)
        self.toolbar.addWidget(toolbar_open_dir)
        self.toolbar.addAction(self.toolbar_copy)
        self.toolbar.addAction(self.toolbar_delete)

        # --- Connect the functions to buttons
        self.toolbar_refresh.triggered.connect(self.read_saves)
        self.toolbar_copy.triggered.connect(self.copy_save)
        self.toolbar_delete.triggered.connect(self.delete_save)

    def set_styling(self):
        if os.path.exists(STYLE_PATH):
            file = QFile(STYLE_PATH)
            print(f"Set PyQT6 style path from {STYLE_PATH}")
        if file.open(QFile.OpenModeFlag.ReadOnly | QFile.OpenModeFlag.Text):
            stream = QTextStream(file)
            self.setStyleSheet(stream.readAll())
            file.close()
        return 0

app = QApplication(sys.argv)
window = MainWindow(save_dir="", appdata_dir = "", notes_dir = "")
if os.path.exists(ICON_PATH):
    window.setWindowIcon(QIcon(ICON_PATH))
window.show()
app.exec()
