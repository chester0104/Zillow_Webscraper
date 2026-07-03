import logging
import os

from PyQt5.QtCore import Qt, QPropertyAnimation, QEasingCurve, QSettings
from PyQt5.QtGui import QFont, QColor, QPixmap, QPainter, QBrush, QIcon
from PyQt5.QtWidgets import (QMainWindow, QVBoxLayout, QHBoxLayout, QPushButton,
                             QLabel, QLineEdit, QWidget, QTableWidget, QTableWidgetItem,
                             QTextEdit, QStackedWidget, QMessageBox, QProgressBar,
                             QSplitter, QHeaderView, QFrame, QGridLayout, QGroupBox,
                             QAction)

logger = logging.getLogger(__name__)


class ThemeManager:
    def __init__(self):
        self.settings = QSettings("ZillowScraper", "Theme")
        self.dark_mode = self.settings.value("dark_mode", True, type=bool)  # Default to dark mode
        
    def get_light_theme(self):
        return """
            QMainWindow {
                background-color: white;
                color: #333333;
            }
            QWidget {
                font-family: 'Arial', sans-serif;
                color: #333333;
                background-color: white;
            }
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #4CAF50, stop:1 #45a049);
                color: white;
                border: none;
                padding: 10px;
                border-radius: 8px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #5CBF60, stop:1 #50b055);
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #3d8b40, stop:1 #358a3a);
            }
            QPushButton:disabled {
                background: #cccccc;
                color: #666666;
            }
            QPushButton#theme_toggle {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #FF9800, stop:1 #F57C00);
                min-width: 240px;
                max-width: 240px;
                padding: 8px;
            }
            QPushButton#theme_toggle:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #FFB74D, stop:1 #FF9800);
            }
            QLineEdit {
                padding: 12px;
                border: 2px solid #e0e0e0;
                border-radius: 8px;
                font-size: 14px;
                background-color: white;
                color: #333333;
            }
            QLineEdit:focus {
                border-color: #4CAF50;
                background-color: white;
            }
            QLineEdit:hover {
                border-color: #c0c0c0;
            }
            QTableWidget {
                gridline-color: #e0e0e0;
                background-color: white;
                alternate-background-color: white;
                border: 1px solid #ddd;
                border-radius: 8px;
                selection-background-color: #e3f2fd;
                color: #333333;
            }
            QTableWidget::item {
                padding: 8px;
                border-bottom: 1px solid #e0e0e0;
                color: #333333;
                background-color: white;
            }
            QTableWidget::item:selected {
                background-color: #bbdefb;
                color: #333333;
            }
            QHeaderView::section {
                background-color: white;
                padding: 10px;
                border: none;
                border-bottom: 2px solid #4CAF50;
                font-weight: bold;
                color: #333;
            }
            QTextEdit {
                background-color: white;
                color: #333333;
                border: 1px solid #ddd;
                border-radius: 5px;
                padding: 5px;
                font-size: 12px;
            }
            QGroupBox {
                font-weight: bold;
                border: 2px solid #e0e0e0;
                border-radius: 10px;
                margin-top: 10px;
                padding-top: 10px;
                background-color: white;
                color: #333333;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 15px;
                padding: 0 8px 0 8px;
                color: #333;
                background-color: white;
            }
            QProgressBar {
                border: 2px solid #e0e0e0;
                border-radius: 8px;
                text-align: center;
                background-color: white;
                height: 25px;
                color: #333333;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #4CAF50, stop:1 #8BC34A);
                border-radius: 6px;
            }
            QLabel {
                color: #333333;
                background-color: white;
            }
            QMenuBar {
                background-color: white;
                color: #333333;
                border-bottom: 1px solid #e0e0e0;
            }
            QMenuBar::item {
                background-color: white;
                padding: 4px 8px;
            }
            QMenuBar::item:selected {
                background-color: #e0e0e0;
            }
            QToolBar {
                background-color: white;
                border: none;
                spacing: 3px;
            }
            QFrame {
                background-color: white;
            }
            QScrollArea {
                background-color: white;
            }
            QStackedWidget {
                background-color: white;
            }
            QSplitter {
                background-color: white;
            }
            QCheckBox {
                color: #333333;
                background-color: white;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
            }
            QCheckBox::indicator:unchecked {
                border: 2px solid #e0e0e0;
                background-color: white;
                border-radius: 3px;
            }
            QCheckBox::indicator:checked {
                border: 2px solid #4CAF50;
                background-color: #4CAF50;
                border-radius: 3px;
            }
        """
        
    def get_dark_theme(self):
        return """
            QMainWindow {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #2b2b2b, stop:1 #1e1e1e);
                color: #ffffff;
            }
            QWidget {
                font-family: 'Arial', sans-serif;
                color: #ffffff;
                background-color: transparent;
            }
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #4CAF50, stop:1 #45a049);
                color: white;
                border: none;
                padding: 10px;
                border-radius: 8px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #5CBF60, stop:1 #50b055);
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #3d8b40, stop:1 #358a3a);
            }
            QPushButton:disabled {
                background: #555555;
                color: #888888;
            }
            QPushButton#theme_toggle {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #FF9800, stop:1 #F57C00);
                min-width: 240px;
                max-width: 240px;
                padding: 8px;
            }
            QPushButton#theme_toggle:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #FFB74D, stop:1 #FF9800);
            }
            QLineEdit {
                padding: 12px;
                border: 2px solid #555555;
                border-radius: 8px;
                font-size: 14px;
                background-color: #3a3a3a;
                color: #ffffff;
            }
            QLineEdit:focus {
                border-color: #4CAF50;
                background-color: #404040;
            }
            QLineEdit:hover {
                border-color: #777777;
            }
            QTableWidget {
                gridline-color: #555555;
                background-color: #2b2b2b;
                alternate-background-color: #353535;
                border: 1px solid #555555;
                border-radius: 8px;
                selection-background-color: #1976D2;
                color: #ffffff;
            }
            QTableWidget::item {
                padding: 8px;
                border-bottom: 1px solid #555555;
                color: #ffffff;
            }
            QTableWidget::item:selected {
                background-color: #1976D2;
                color: #ffffff;
            }
            QHeaderView::section {
                background-color: #404040;
                padding: 10px;
                border: none;
                border-bottom: 2px solid #4CAF50;
                font-weight: bold;
                color: #ffffff;
            }
            QTextEdit {
                background-color: #1e1e1e;
                color: #ffffff;
                border: 1px solid #555555;
                border-radius: 5px;
                padding: 5px;
                font-size: 12px;
            }
            QGroupBox {
                font-weight: bold;
                border: 2px solid #555555;
                border-radius: 10px;
                margin-top: 10px;
                padding-top: 10px;
                background-color: #2b2b2b;
                color: #ffffff;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 15px;
                padding: 0 8px 0 8px;
                color: #ffffff;
                background-color: #2b2b2b;
            }
            QProgressBar {
                border: 2px solid #555555;
                border-radius: 8px;
                text-align: center;
                background-color: #404040;
                height: 25px;
                color: #ffffff;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #4CAF50, stop:1 #8BC34A);
                border-radius: 6px;
            }
            QLabel {
                color: #ffffff;
            }
            QMenuBar {
                background-color: #2b2b2b;
                color: #ffffff;
                border-bottom: 1px solid #555555;
            }
            QMenuBar::item {
                background-color: transparent;
                padding: 4px 8px;
                color: #ffffff;
            }
            QMenuBar::item:selected {
                background-color: #404040;
            }
            QToolBar {
                background-color: #2b2b2b;
                border: none;
                spacing: 3px;
            }
            QCheckBox {
                color: #ffffff;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
            }
            QCheckBox::indicator:unchecked {
                border: 2px solid #555555;
                background-color: #2b2b2b;
                border-radius: 3px;
            }
            QCheckBox::indicator:checked {
                border: 2px solid #4CAF50;
                background-color: #4CAF50;
                border-radius: 3px;
            }
        """

    def save_theme_preference(self, dark_mode):
        self.dark_mode = dark_mode
        self.settings.setValue("dark_mode", dark_mode)


class AnimatedButton(QPushButton):
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setMinimumSize(220, 90)
        self.setFont(QFont("Arial", 14, QFont.Bold))
        
        self.animation = QPropertyAnimation(self, b"geometry")
        self.animation.setDuration(200)
        self.animation.setEasingCurve(QEasingCurve.OutCubic)


class StatusIndicator(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.status = "idle"
        self.setFixedSize(20, 20)
        
    def set_status(self, status):
        self.status = status
        self.update()
        
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        if self.status == "idle":
            painter.setBrush(QBrush(QColor("gray")))
        elif self.status == "running":
            painter.setBrush(QBrush(QColor("#FFA500")))
        elif self.status == "success":
            painter.setBrush(QBrush(QColor("#4CAF50")))
        elif self.status == "error":
            painter.setBrush(QBrush(QColor("#F44336")))
            
        painter.drawEllipse(0, 0, 20, 20)


class ModernTable(QTableWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAlternatingRowColors(True)
        self.setSelectionBehavior(QTableWidget.SelectRows)


class ModernInputGroup(QGroupBox):
    def __init__(self, title, placeholder_text, parent=None):
        super().__init__(title, parent)
        self.setup_ui(placeholder_text)
        
    def setup_ui(self, placeholder_text):
        layout = QVBoxLayout()
        
        input_layout = QHBoxLayout()
        
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText(placeholder_text)
        self.url_input.setFont(QFont("Arial", 12))  # Match terminal font size
        
        self.start_button = QPushButton("Start Scraping")
        self.start_button.setMinimumSize(130, 45)
        self.start_button.setFont(QFont("Arial", 11, QFont.Bold))
        
        input_layout.addWidget(self.url_input, 3)
        input_layout.addWidget(self.start_button)
        
        layout.addLayout(input_layout)
        self.setLayout(layout)


class ProgressSection(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
        
    def setup_ui(self):
        layout = QVBoxLayout()
        
        status_layout = QHBoxLayout()
        
        self.status_indicator = StatusIndicator()
        self.status_label = QLabel("Ready to start scraping")
        self.status_label.setFont(QFont("Arial", 11))
        
        status_layout.addWidget(self.status_indicator)
        status_layout.addWidget(self.status_label)
        status_layout.addStretch()
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        
        layout.addLayout(status_layout)
        layout.addWidget(self.progress_bar)
        self.setLayout(layout)
        
    def set_status(self, status, message):
        self.status_indicator.set_status(status)
        self.status_label.setText(message)
        
    def show_progress(self, show=True):
        self.progress_bar.setVisible(show)
        if show:
            self.progress_bar.setRange(0, 0)


class ResultsPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
        
    def setup_ui(self):
        layout = QVBoxLayout()
        
        header_layout = QHBoxLayout()
        results_label = QLabel("Results")
        results_label.setFont(QFont("Arial", 14, QFont.Bold))
        
        self.record_count_label = QLabel("0 records")
        self.record_count_label.setStyleSheet("font-style: italic;")
        
        header_layout.addWidget(results_label)
        header_layout.addStretch()
        header_layout.addWidget(self.record_count_label)
        
        layout.addLayout(header_layout)
        
        splitter = QSplitter(Qt.Vertical)
        
        self.table = ModernTable()
        splitter.addWidget(self.table)
        
        log_container = QGroupBox("Scraping Log")
        log_layout = QVBoxLayout()
        
        self.log_output = QTextEdit()
        self.log_output.setMaximumHeight(120)
        self.log_output.setFont(QFont("Consolas", 9))
        
        log_layout.addWidget(self.log_output)
        log_container.setLayout(log_layout)
        splitter.addWidget(log_container)
        
        splitter.setSizes([400, 120])
        
        layout.addWidget(splitter)
        self.setLayout(layout)
        
    def update_table(self, csv_filename):
        try:
            import pandas as pd
            df = pd.read_csv(csv_filename)
            
            self.table.setRowCount(len(df))
            self.table.setColumnCount(len(df.columns))
            self.table.setHorizontalHeaderLabels(df.columns.tolist())
            
            for i in range(len(df)):
                for j in range(len(df.columns)):
                    value = str(df.iloc[i, j]) if pd.notna(df.iloc[i, j]) else ""
                    item = QTableWidgetItem(value)
                    self.table.setItem(i, j, item)
            
            header = self.table.horizontalHeader()
            header.setSectionResizeMode(QHeaderView.ResizeToContents)
            
            self.record_count_label.setText(f"{len(df)} records")
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load CSV file: {str(e)}")
    
    def clear_results(self):
        self.table.setRowCount(0)
        self.table.setColumnCount(0)
        self.record_count_label.setText("0 records")
        self.log_output.clear()
    
    def append_log(self, message):
        self.log_output.append(message)
        scrollbar = self.log_output.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())


class ModernScraperInterface(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Zillow Scraper Pro")
        self.showMaximized()
        
        # Set window icon
        self.set_window_icon()
        
        self.theme_manager = ThemeManager()
        
        self.setup_menu_bar()
        self.setup_ui()
        self.apply_theme()
        
        self.setAttribute(Qt.WA_DeleteOnClose, False)
        
    def set_window_icon(self):
        images_dir = os.path.join(os.path.dirname(__file__), '..', 'images')
        for name in ('zillow_icon.ico', 'zillow_icon.png'):
            path = os.path.join(images_dir, name)
            if os.path.exists(path):
                self.setWindowIcon(QIcon(path))
                return
        logger.debug("Window icon not found in %s", images_dir)
        
    def setup_menu_bar(self):
        menubar = self.menuBar()
        
        view_menu = menubar.addMenu('View')
        
        self.dark_mode_action = QAction('Dark Mode', self, checkable=True)
        self.dark_mode_action.setChecked(self.theme_manager.dark_mode)
        self.dark_mode_action.triggered.connect(self.toggle_dark_mode)
        view_menu.addAction(self.dark_mode_action)
        
        view_menu.addSeparator()
        
        fullscreen_action = QAction('Toggle Fullscreen', self)
        fullscreen_action.setShortcut('F11')
        fullscreen_action.triggered.connect(self.toggle_fullscreen)
        view_menu.addAction(fullscreen_action)
        
        window_menu = view_menu.addMenu('Window Size')
        
        maximize_action = QAction('Maximize', self)
        maximize_action.triggered.connect(self.showMaximized)
        window_menu.addAction(maximize_action)
        
        normal_action = QAction('Normal Size', self)
        normal_action.triggered.connect(self.show_normal_size)
        window_menu.addAction(normal_action)
        
    def setup_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        self.stacked_widget = QStackedWidget()
        
        self.create_welcome_screen()
        self.create_town_scraper_screen()
        self.create_agent_scraper_screen()
        
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(self.stacked_widget)
        central_widget.setLayout(main_layout)
        
    def create_welcome_screen(self):
        welcome_screen = QWidget()
        layout = QVBoxLayout()
        layout.setSpacing(30)
        layout.setContentsMargins(50, 50, 50, 50)
        
        # Theme toggle button at the top right
        top_bar = QHBoxLayout()
        top_bar.addStretch()
        
        self.theme_toggle_button = QPushButton("🌙 Dark Mode" if self.theme_manager.dark_mode else "☀️ Light Mode")
        self.theme_toggle_button.setObjectName("theme_toggle")
        self.theme_toggle_button.clicked.connect(self.toggle_theme_from_button)
        top_bar.addWidget(self.theme_toggle_button)
        
        layout.addLayout(top_bar)
        
        header_frame = QFrame()
        header_layout = QVBoxLayout()
        
        # Logo and title layout
        title_layout = QHBoxLayout()
        title_layout.setAlignment(Qt.AlignCenter)
        
        logo_path = os.path.join(os.path.dirname(__file__), '..', 'images', 'zillow_logo.png')
        if os.path.exists(logo_path):
            pixmap = QPixmap(logo_path)
            if not pixmap.isNull():
                scaled_pixmap = pixmap.scaled(500, 500, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                logo_label = QLabel()
                logo_label.setPixmap(scaled_pixmap)
                logo_label.setAlignment(Qt.AlignCenter)
                title_layout.addWidget(logo_label)
        
        # Title text
        title = QLabel("Scraper Pro")
        title.setAlignment(Qt.AlignCenter)
        title.setFont(QFont("Arial", 32, QFont.Bold))
        
        title_layout.addWidget(title)
        
        subtitle = QLabel("Professional Real Estate Data Extraction Tool")
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setFont(QFont("Arial", 16))
        
        header_layout.addLayout(title_layout)
        header_layout.addWidget(subtitle)
        header_frame.setLayout(header_layout)
        layout.addWidget(header_frame)
        
        buttons_frame = QFrame()
        buttons_layout = QGridLayout()
        buttons_layout.setSpacing(30)
        
        self.town_button = AnimatedButton("🏘️ Scrape Town Data")
        self.town_button.clicked.connect(self.show_town_scraper)
        
        town_desc = QLabel("Extract sold property data from entire towns and neighborhoods")
        town_desc.setAlignment(Qt.AlignCenter)
        town_desc.setFont(QFont("Arial", 11))
        town_desc.setWordWrap(True)
        
        self.agent_button = AnimatedButton("👨‍💼 Scrape Agent Data")
        self.agent_button.clicked.connect(self.show_agent_scraper)
        
        agent_desc = QLabel("Analyze real estate agent performance and sold property history")
        agent_desc.setAlignment(Qt.AlignCenter)
        agent_desc.setFont(QFont("Arial", 11))
        agent_desc.setWordWrap(True)
        
        buttons_layout.addWidget(self.town_button, 0, 0)
        buttons_layout.addWidget(town_desc, 1, 0)
        buttons_layout.addWidget(self.agent_button, 0, 1)
        buttons_layout.addWidget(agent_desc, 1, 1)
        
        buttons_frame.setLayout(buttons_layout)
        layout.addWidget(buttons_frame)
        
        layout.addStretch()
        
        footer = QLabel("© 2025 Zillow Scraper Pro - Advanced Real Estate Analytics")
        footer.setAlignment(Qt.AlignCenter)
        footer.setFont(QFont("Arial", 10))
        layout.addWidget(footer)
        
        welcome_screen.setLayout(layout)
        self.stacked_widget.addWidget(welcome_screen)
        
    def create_town_scraper_screen(self):
        town_screen = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)
        
        header_layout = QHBoxLayout()
        back_button = QPushButton("← Back to Menu")
        back_button.clicked.connect(self.show_welcome_screen)
        back_button.setMaximumWidth(300)
        
        header_title = QLabel("🏘️ Town Data Scraper")
        header_title.setFont(QFont("Arial", 20, QFont.Bold))
        
        # Theme toggle in header
        self.town_theme_toggle = QPushButton("🌙 Dark Mode" if self.theme_manager.dark_mode else "☀️ Light Mode")
        self.town_theme_toggle.setObjectName("theme_toggle")
        self.town_theme_toggle.clicked.connect(self.toggle_theme_from_button)
        
        header_layout.addWidget(back_button)
        header_layout.addWidget(header_title)
        header_layout.addStretch()
        header_layout.addWidget(self.town_theme_toggle)
        layout.addLayout(header_layout)
        
        self.town_input_group = ModernInputGroup(
            "Enter Zillow Town URL",
            "https://www.zillow.com/belmont-ma/sold/"
        )
        self.town_input_group.start_button.clicked.connect(self.start_town_scraping)
        layout.addWidget(self.town_input_group)
        
        self.town_progress = ProgressSection()
        layout.addWidget(self.town_progress)
        
        self.town_results = ResultsPanel()
        layout.addWidget(self.town_results, 1)
        
        town_screen.setLayout(layout)
        self.stacked_widget.addWidget(town_screen)
        
    def create_agent_scraper_screen(self):
        agent_screen = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)
        
        header_layout = QHBoxLayout()
        back_button = QPushButton("← Back to Menu")
        back_button.clicked.connect(self.show_welcome_screen)
        back_button.setMaximumWidth(300)
        
        header_title = QLabel("👨‍💼 Agent Data Scraper")
        header_title.setFont(QFont("Arial", 20, QFont.Bold))
        
        # Theme toggle in header
        self.agent_theme_toggle = QPushButton("🌙 Dark Mode" if self.theme_manager.dark_mode else "☀️ Light Mode")
        self.agent_theme_toggle.setObjectName("theme_toggle")
        self.agent_theme_toggle.clicked.connect(self.toggle_theme_from_button)
        
        header_layout.addWidget(back_button)
        header_layout.addWidget(header_title)
        header_layout.addStretch()
        header_layout.addWidget(self.agent_theme_toggle)
        layout.addLayout(header_layout)
        
        self.agent_input_group = ModernInputGroup(
            "Enter Zillow Agent URL",
            "https://www.zillow.com/profile/agent-name/"
        )
        self.agent_input_group.start_button.clicked.connect(self.start_agent_scraping)
        layout.addWidget(self.agent_input_group)
        
        self.agent_progress = ProgressSection()
        layout.addWidget(self.agent_progress)
        
        self.agent_results = ResultsPanel()
        layout.addWidget(self.agent_results, 1)
        
        agent_screen.setLayout(layout)
        self.stacked_widget.addWidget(agent_screen)
        
    def apply_theme(self):
        if self.theme_manager.dark_mode:
            self.setStyleSheet(self.theme_manager.get_dark_theme())
        else:
            self.setStyleSheet(self.theme_manager.get_light_theme())
    
    def toggle_dark_mode(self, checked):
        self.theme_manager.save_theme_preference(checked)
        self.apply_theme()
        self.update_theme_buttons()
        
    def toggle_theme_from_button(self):
        self.theme_manager.dark_mode = not self.theme_manager.dark_mode
        self.theme_manager.save_theme_preference(self.theme_manager.dark_mode)
        self.dark_mode_action.setChecked(self.theme_manager.dark_mode)
        self.apply_theme()
        self.update_theme_buttons()
        
    def update_theme_buttons(self):
        button_text = "🌙 Dark Mode" if self.theme_manager.dark_mode else "☀️ Light Mode"
        
        if hasattr(self, 'theme_toggle_button'):
            self.theme_toggle_button.setText(button_text)
        if hasattr(self, 'town_theme_toggle'):
            self.town_theme_toggle.setText(button_text)
        if hasattr(self, 'agent_theme_toggle'):
            self.agent_theme_toggle.setText(button_text)
        
    def toggle_fullscreen(self):
        if self.isFullScreen():
            self.showMaximized()
        else:
            self.showFullScreen()
            
    def show_normal_size(self):
        self.showNormal()
        self.resize(1400, 900)
        
    def show_welcome_screen(self):
        self.stacked_widget.setCurrentIndex(0)
        
    def show_town_scraper(self):
        self.stacked_widget.setCurrentIndex(1)
        self.town_results.clear_results()
        self.town_progress.set_status("idle", "Ready to start scraping")
        
    def show_agent_scraper(self):
        self.stacked_widget.setCurrentIndex(2)
        self.agent_results.clear_results()
        self.agent_progress.set_status("idle", "Ready to start scraping")
        
    def start_town_scraping(self):
        url = self.town_input_group.url_input.text().strip()
        if not self.validate_url(url):
            return
            
        self.town_input_group.start_button.setEnabled(False)
        self.town_progress.set_status("running", "Initializing town scraper...")
        self.town_progress.show_progress(True)
        self.town_results.clear_results()
        
        self.start_scraping_thread("town", url)
        
    def start_agent_scraping(self):
        url = self.agent_input_group.url_input.text().strip()
        if not self.validate_url(url):
            return
            
        self.agent_input_group.start_button.setEnabled(False)
        self.agent_progress.set_status("running", "Initializing agent scraper...")
        self.agent_progress.show_progress(True)
        self.agent_results.clear_results()
        
        self.start_scraping_thread("agent", url)
        
    def validate_url(self, url):
        if not url:
            QMessageBox.warning(self, "Input Error", "Please enter a URL")
            return False
            
        if not url.startswith('http') or 'zillow.com' not in url:
            QMessageBox.warning(self, "Invalid URL", "Please enter a valid Zillow URL")
            return False
            
        return True
        
    def start_scraping_thread(self, scraper_type, url):
        try:
            from main import ScraperThread
        except ImportError:
            from src.main import ScraperThread

        self.scraper_thread = ScraperThread(scraper_type, url)
        
        if scraper_type == "town":
            self.scraper_thread.finished.connect(self.on_town_scraping_finished)
            self.scraper_thread.error.connect(self.on_town_scraping_error)
            self.scraper_thread.progress_update.connect(self.town_results.append_log)
        else:
            self.scraper_thread.finished.connect(self.on_agent_scraping_finished)
            self.scraper_thread.error.connect(self.on_agent_scraping_error)
            self.scraper_thread.progress_update.connect(self.agent_results.append_log)
            
        self.scraper_thread.start()
        
    def on_town_scraping_finished(self, csv_filename):
        self.town_progress.show_progress(False)
        self.town_input_group.start_button.setEnabled(True)
        self.town_progress.set_status("success", f"Scraping completed! Data saved to: {csv_filename}")
        self.town_results.update_table(csv_filename)
        
        QMessageBox.information(self, "Scraping Complete", 
                               f"Town scraping completed successfully!\nData saved to: {csv_filename}")
        
    def on_agent_scraping_finished(self, csv_filename):
        self.agent_progress.show_progress(False)
        self.agent_input_group.start_button.setEnabled(True)
        self.agent_progress.set_status("success", f"Scraping completed! Data saved to: {csv_filename}")
        self.agent_results.update_table(csv_filename)
        
        QMessageBox.information(self, "Scraping Complete", 
                               f"Agent scraping completed successfully!\nData saved to: {csv_filename}")
        
    def on_town_scraping_error(self, error_message):
        self.town_progress.show_progress(False)
        self.town_input_group.start_button.setEnabled(True)
        self.town_progress.set_status("error", f"Scraping failed: {error_message}")
        
        QMessageBox.critical(self, "Scraping Error", f"Town scraping failed: {error_message}")
        
    def on_agent_scraping_error(self, error_message):
        self.agent_progress.show_progress(False)
        self.agent_input_group.start_button.setEnabled(True)
        self.agent_progress.set_status("error", f"Scraping failed: {error_message}")
        
        QMessageBox.critical(self, "Scraping Error", f"Agent scraping failed: {error_message}")