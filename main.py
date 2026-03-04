import sys
import random
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QGridLayout, QFrame
)
from PyQt6.QtCore import Qt, QTimer, QUrl
from PyQt6.QtGui import QFont, QPalette, QColor, QPainter
from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput
import os

class TranslucentBackgroundWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        # Enable semi-transparency for this widget
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QColor(30, 30, 30, 200)) # Dark gray with alpha=200
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(self.rect(), 15, 15)

class TeamRandomizerApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Sorteio Fortnite 3x3")
        self.setFixedSize(600, 500)

        # Make the main window translucent
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        # Initial names
        self.initial_names = [
            "Henrique", "Gunogyy", "Penha", "Rosiel", "Talisson", "A definir"
        ]
        self.name_inputs = []

        # Setup UI
        self.init_ui()

    def init_ui(self):
        # Create central widget using our translucent rounded background
        central_widget = TranslucentBackgroundWidget(self)
        self.setCentralWidget(central_widget)

        # Main layout
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(30, 30, 30, 30)
        main_layout.setSpacing(20)

        # Title
        title_label = QLabel("Torneio Fortnite 3x3")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setFont(QFont("Arial", 24, QFont.Weight.Bold))
        title_label.setStyleSheet("color: white;")
        main_layout.addWidget(title_label)

        # Inputs Section
        inputs_layout = QGridLayout()
        inputs_layout.setSpacing(10)

        for i, name in enumerate(self.initial_names):
            row = i // 2
            col = i % 2

            input_field = QLineEdit(name)
            input_field.setFont(QFont("Arial", 12))
            input_field.setStyleSheet("""
                QLineEdit {
                    background-color: rgba(50, 50, 50, 150);
                    color: white;
                    border: 1px solid #555;
                    border-radius: 5px;
                    padding: 8px;
                }
                QLineEdit:focus {
                    border: 1px solid #00BFFF;
                }
            """)
            self.name_inputs.append(input_field)
            inputs_layout.addWidget(input_field, row, col)

        main_layout.addLayout(inputs_layout)

        # Sort Button
        self.sort_btn = QPushButton("SORTEAR TIMES")
        self.sort_btn.setFont(QFont("Arial", 14, QFont.Weight.Bold))
        self.sort_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.sort_btn.setStyleSheet("""
            QPushButton {
                background-color: #00BFFF;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 12px;
            }
            QPushButton:hover {
                background-color: #009ACD;
            }
            QPushButton:pressed {
                background-color: #00688B;
            }
            QPushButton:disabled {
                background-color: #555;
                color: #888;
            }
        """)
        self.sort_btn.clicked.connect(self.start_draw)
        main_layout.addWidget(self.sort_btn)

        # Results Section (2 Columns)
        results_layout = QHBoxLayout()
        results_layout.setSpacing(20)

        # Team 1
        team1_frame = QFrame()
        team1_frame.setStyleSheet("""
            QFrame {
                background-color: rgba(0, 0, 0, 100);
                border-radius: 10px;
                border: 1px solid #333;
            }
        """)
        team1_layout = QVBoxLayout(team1_frame)

        team1_title = QLabel("Time 1")
        team1_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        team1_title.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        team1_title.setStyleSheet("color: #FF5555; background: transparent; border: none;")
        team1_layout.addWidget(team1_title)

        self.team1_labels = []
        for _ in range(3):
            lbl = QLabel("?")
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setFont(QFont("Arial", 14))
            lbl.setStyleSheet("color: white; background: transparent; border: none;")
            self.team1_labels.append(lbl)
            team1_layout.addWidget(lbl)

        results_layout.addWidget(team1_frame)

        # Team 2
        team2_frame = QFrame()
        team2_frame.setStyleSheet("""
            QFrame {
                background-color: rgba(0, 0, 0, 100);
                border-radius: 10px;
                border: 1px solid #333;
            }
        """)
        team2_layout = QVBoxLayout(team2_frame)

        team2_title = QLabel("Time 2")
        team2_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        team2_title.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        team2_title.setStyleSheet("color: #5555FF; background: transparent; border: none;")
        team2_layout.addWidget(team2_title)

        self.team2_labels = []
        for _ in range(3):
            lbl = QLabel("?")
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setFont(QFont("Arial", 14))
            lbl.setStyleSheet("color: white; background: transparent; border: none;")
            self.team2_labels.append(lbl)
            team2_layout.addWidget(lbl)

        results_layout.addWidget(team2_frame)

        main_layout.addLayout(results_layout)

        # Animation Variables
        self.timer = QTimer()
        self.timer.timeout.connect(self.animate_draw)
        self.animation_ticks = 0
        self.max_ticks = 20 # Number of shuffles before stopping
        self.current_names = []

        # Audio Setup
        self.setup_audio()

    def setup_audio(self):
        # Media players
        self.player_spin = QMediaPlayer()
        self.audio_output_spin = QAudioOutput()
        self.player_spin.setAudioOutput(self.audio_output_spin)

        self.player_finish = QMediaPlayer()
        self.audio_output_finish = QAudioOutput()
        self.player_finish.setAudioOutput(self.audio_output_finish)

        # Replace these filenames with the actual audio files you have
        # e.g., "roleta.mp3" and "pronto.mp3" in the same directory
        base_dir = os.path.dirname(os.path.abspath(__file__))
        spin_path = os.path.join(base_dir, "audio_roleta.mp3")
        finish_path = os.path.join(base_dir, "audio_pronto.mp3")

        # Only set sources if files exist to avoid errors,
        # but the logic is ready for when you add the files.
        if os.path.exists(spin_path):
            self.player_spin.setSource(QUrl.fromLocalFile(spin_path))
        if os.path.exists(finish_path):
            self.player_finish.setSource(QUrl.fromLocalFile(finish_path))

    def start_draw(self):
        # Get names from inputs
        self.current_names = [input_field.text().strip() or "Jogador" for input_field in self.name_inputs]

        # Disable button during animation
        self.sort_btn.setEnabled(False)
        self.sort_btn.setText("SORTEANDO...")

        # Play spin audio
        self.player_spin.setPosition(0)
        self.player_spin.play()

        # Start animation timer (interval in ms)
        self.animation_ticks = 0
        self.timer.start(100) # Fast shuffling

    def animate_draw(self):
        self.animation_ticks += 1

        # Shuffle a copy of names just for visual effect
        shuffled = self.current_names.copy()
        random.shuffle(shuffled)

        # Update labels with temporary names
        for i in range(3):
            self.team1_labels[i].setText(shuffled[i])
            self.team2_labels[i].setText(shuffled[i+3])

        # Stop animation
        if self.animation_ticks >= self.max_ticks:
            self.timer.stop()
            self.finish_draw()

    def finish_draw(self):
        # Stop spin audio and play finish audio
        self.player_spin.stop()
        self.player_finish.setPosition(0)
        self.player_finish.play()

        # Final shuffle for the actual result
        final_shuffled = self.current_names.copy()
        random.shuffle(final_shuffled)

        # Set final text and highlight
        for i in range(3):
            self.team1_labels[i].setText(final_shuffled[i])
            self.team1_labels[i].setStyleSheet("color: #00FF00; font-weight: bold; background: transparent; border: none;")

            self.team2_labels[i].setText(final_shuffled[i+3])
            self.team2_labels[i].setStyleSheet("color: #00FF00; font-weight: bold; background: transparent; border: none;")

        # Re-enable button
        self.sort_btn.setEnabled(True)
        self.sort_btn.setText("SORTEAR NOVAMENTE")

        # Reset color after 2 seconds
        QTimer.singleShot(2000, self.reset_colors)

    def reset_colors(self):
        for i in range(3):
            self.team1_labels[i].setStyleSheet("color: white; background: transparent; border: none;")
            self.team2_labels[i].setStyleSheet("color: white; background: transparent; border: none;")

if __name__ == "__main__":
    app = QApplication(sys.argv)

    window = TeamRandomizerApp()
    window.show()
    sys.exit(app.exec())
