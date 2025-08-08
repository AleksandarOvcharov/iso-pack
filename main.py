import sys
import os
import pycdlib
from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QFileDialog, QListWidget, QLabel, QMessageBox, QProgressBar

class IsoPack(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('ISO Pack')
        self.setGeometry(100, 100, 500, 400)
        self.setStyleSheet("""
            QWidget {
                font-size: 14px;
            }
            QPushButton {
                background-color: #007BFF;
                color: white;
                border: none;
                padding: 10px 24px;
                text-align: center;
                font-size: 14px;
                margin: 4px 2px;
                border-radius: 8px;
            }
            QPushButton:hover {
                background-color: #0069D9;
            }
            #create_iso_button {
                background-color: #28A745; /* Green */
            }
            #create_iso_button:hover {
                background-color: #218838;
            }
            QListWidget {
                border: 1px solid #ccc;
                border-radius: 4px;
            }
            QLabel {
                font-weight: bold;
                margin-bottom: 5px;
            }
        """)

        self.files_to_add = []

        # Main layout
        main_layout = QVBoxLayout()

        # Label for the file list
        self.label = QLabel('Files to be included in the ISO:')
        main_layout.addWidget(self.label)

        # List widget to display selected files
        self.file_list_widget = QListWidget()
        self.file_list_widget.setSelectionMode(QListWidget.SelectionMode.SingleSelection)
        main_layout.addWidget(self.file_list_widget)

        # Button layout
        button_layout = QHBoxLayout()

        # Button to add files
        self.add_files_button = QPushButton('Add Files')
        self.add_files_button.clicked.connect(self.add_files)
        button_layout.addWidget(self.add_files_button)

        # Button to remove selected file
        self.remove_file_button = QPushButton('Remove Selected')
        self.remove_file_button.clicked.connect(self.remove_selected_file)
        button_layout.addWidget(self.remove_file_button)

        # Button to clear all files
        self.clear_all_button = QPushButton('Clear All')
        self.clear_all_button.clicked.connect(self.clear_all_files)
        button_layout.addWidget(self.clear_all_button)
        
        main_layout.addLayout(button_layout)

        # Button to create the ISO
        self.create_iso_button = QPushButton('Create ISO')
        self.create_iso_button.setObjectName('create_iso_button')
        self.create_iso_button.clicked.connect(self.create_iso)
        main_layout.addWidget(self.create_iso_button)

        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.hide()
        main_layout.addWidget(self.progress_bar)

        self.setLayout(main_layout)

        self.iso_creation_thread = None

    def add_files(self):
        files, _ = QFileDialog.getOpenFileNames(self, 'Select Files')
        if files:
            for file in files:
                if file not in self.files_to_add:
                    self.files_to_add.append(file)
                    self.file_list_widget.addItem(file)

    def remove_selected_file(self):
        selected_items = self.file_list_widget.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, 'No Selection', 'Please select a file to remove.')
            return
        for item in selected_items:
            file_path = item.text()
            self.files_to_add.remove(file_path)
            self.file_list_widget.takeItem(self.file_list_widget.row(item))

    def clear_all_files(self):
        if not self.files_to_add:
            return
        reply = QMessageBox.question(self, 'Confirm Clear',
                                       'Are you sure you want to remove all files from the list?',
                                       QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                       QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            self.files_to_add.clear()
            self.file_list_widget.clear()

    def create_iso(self):
        if not self.files_to_add:
            QMessageBox.warning(self, 'No Files', 'Please add files before creating an ISO.')
            return

        save_path, _ = QFileDialog.getSaveFileName(self, 'Save ISO File', '', 'ISO Files (*.iso)')
        if not save_path:
            return

        self.create_iso_button.setEnabled(False)
        self.create_iso_button.setText('Creating ISO...')

        self.progress_bar.setValue(0)
        self.progress_bar.show()

        self.iso_creation_thread = IsoCreationThread(self.files_to_add, save_path)
        self.iso_creation_thread.finished.connect(self.on_iso_creation_finished)
        self.iso_creation_thread.error.connect(self.on_iso_creation_error)
        self.iso_creation_thread.progress.connect(self.update_progress_bar)
        self.iso_creation_thread.start()

    def on_iso_creation_finished(self, save_path):
        self.create_iso_button.setEnabled(True)
        self.create_iso_button.setText('Create ISO')
        QMessageBox.information(self, 'Success', f'ISO file created successfully at {save_path}')
        self.files_to_add.clear()
        self.file_list_widget.clear()

    def on_iso_creation_error(self, error_message):
        self.create_iso_button.setEnabled(True)
        self.create_iso_button.setText('Create ISO')
        self.progress_bar.hide()
        QMessageBox.critical(self, 'Error', f'Failed to create ISO file: {error_message}')

    def update_progress_bar(self, value):
        self.progress_bar.setValue(value)

def main():
    app = QApplication(sys.argv)
    window = IsoPack()
    window.show()
    sys.exit(app.exec())

class IsoCreationThread(QThread):
    finished = pyqtSignal(str)
    error = pyqtSignal(str)
    progress = pyqtSignal(int)

    def __init__(self, files_to_add, save_path):
        super().__init__()
        self.files_to_add = files_to_add
        self.save_path = save_path

    def run(self):
        try:
            iso = pycdlib.PyCdlib()
            iso.new(interchange_level=3, joliet=True)

            total_files = len(self.files_to_add)
            for i, file_path in enumerate(self.files_to_add):
                original_filename = os.path.basename(file_path)
                iso9660_name = ''.join(c if c.isalnum() or c == '_' else '_' for c in original_filename.upper())
                if '.' in iso9660_name:
                    name, ext = iso9660_name.rsplit('.', 1)
                    iso9660_name = name[:8] + '.' + ext[:3]
                else:
                    iso9660_name = iso9660_name[:8]
                iso.add_file(file_path, f'/{iso9660_name};1', joliet_path=f'/{original_filename}')
                progress_value = int(((i + 1) / total_files) * 95)  # Go to 95%, 100% after write
                self.progress.emit(progress_value)

            iso.write(self.save_path)
            iso.close()
            self.progress.emit(100)
            self.finished.emit(self.save_path)
        except Exception as e:
            self.error.emit(str(e))

if __name__ == '__main__':
    main()
