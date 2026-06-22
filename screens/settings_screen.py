from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QSlider,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from services.settings import DEFAULTS, load_settings, save_settings
from ui.widgets.common import GoldenActionButton, ScreenHeader, StatusFooter


class SettingsScreen(QWidget):
    closed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.settings = load_settings()
        lay = QVBoxLayout(self)
        lay.addWidget(ScreenHeader("Настройки", centered=True))

        tabs = QTabWidget()
        tabs.addTab(self._appearance_tab(), "Внешний вид")
        tabs.addTab(self._advanced_tab(), "Дополнительно")
        lay.addWidget(tabs, stretch=1)

        actions = QGroupBox("Управление настройками")
        a = QHBoxLayout(actions)
        save = GoldenActionButton("Сохранить")
        save.clicked.connect(self._save)
        std = GoldenActionButton("Стандарт")
        std.clicked.connect(self._defaults)
        cancel = GoldenActionButton("Отмена")
        cancel.clicked.connect(self.closed.emit)
        a.addWidget(save)
        a.addWidget(std)
        a.addWidget(cancel)
        lay.addWidget(actions)
        lay.addWidget(StatusFooter())

    def _appearance_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        sample = QTextEdit("Образец")
        sample.setMinimumHeight(120)
        lay.addWidget(QLabel("Образец"))
        lay.addWidget(sample)

        self.font_slider = QSlider(Qt.Orientation.Horizontal)
        self.font_slider.setRange(10, 32)
        self.font_slider.setValue(self.settings["font_size"])
        lay.addWidget(QLabel(f"Размер шрифта ({self.settings['font_size']})"))
        lay.addWidget(self.font_slider)

        form = QFormLayout()
        self.font_combo = QComboBox()
        self.font_combo.addItems(["Tahoma", "Arial", "Times New Roman"])
        self.font_combo.setCurrentText(self.settings["font_family"])
        form.addRow("Шрифт:", self.font_combo)
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["Golden (internal)"])
        form.addRow("Тема оформления:", self.theme_combo)
        lay.addLayout(form)
        lay.addStretch()
        return w

    def _advanced_tab(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        w = QWidget()
        lay = QVBoxLayout(w)

        self.tasks_slider = QSlider(Qt.Orientation.Horizontal)
        self.tasks_slider.setRange(1, 105)
        self.tasks_slider.setValue(self.settings["tasks_in_self_work"])
        lay.addWidget(QLabel(f"Количество задач в самостоятельной работе ({self.settings['tasks_in_self_work']})"))
        lay.addWidget(self.tasks_slider)

        self.cb_smileys = QCheckBox("Включить смайлики при ошибочном ответе")
        self.cb_smileys.setChecked(self.settings["smileys_on_error"])
        self.cb_numbers = QCheckBox("Включить отображение нумерации компонент при выборе параметров")
        self.cb_numbers.setChecked(self.settings["show_component_numbers"])
        self.cb_remember = QCheckBox("Запоминать выбранные параметры для тестирования")
        self.cb_remember.setChecked(self.settings["remember_params"])
        self.cb_applause = QCheckBox("Включить аплодисменты")
        self.cb_applause.setChecked(self.settings["applause"])
        for cb in (self.cb_smileys, self.cb_numbers, self.cb_remember, self.cb_applause):
            lay.addWidget(cb)

        g = QGroupBox("Для таблицы «Уровень развития» в результатах по умолчанию показывать...")
        gl = QVBoxLayout(g)
        self.results_mode = QButtonGroup(self)
        for i, t in enumerate([
            "Пройденные компоненты (с учётом предыдущих прохождений)",
            "Только отмеченные компоненты",
            "Все",
        ]):
            rb = QRadioButton(t)
            if i == 1:
                rb.setChecked(True)
            self.results_mode.addButton(rb, i)
            gl.addWidget(rb)
        lay.addWidget(g)
        lay.addStretch()
        scroll.setWidget(w)
        return scroll

    def _collect(self) -> dict:
        data = dict(self.settings)
        data["font_size"] = self.font_slider.value()
        data["font_family"] = self.font_combo.currentText()
        data["tasks_in_self_work"] = self.tasks_slider.value()
        data["smileys_on_error"] = self.cb_smileys.isChecked()
        data["show_component_numbers"] = self.cb_numbers.isChecked()
        data["remember_params"] = self.cb_remember.isChecked()
        data["applause"] = self.cb_applause.isChecked()
        return data

    def reload(self) -> None:
        self.settings = load_settings()
        self.font_slider.setValue(self.settings["font_size"])
        self.font_combo.setCurrentText(self.settings["font_family"])
        self.tasks_slider.setValue(self.settings["tasks_in_self_work"])
        self.cb_smileys.setChecked(self.settings["smileys_on_error"])
        self.cb_numbers.setChecked(self.settings["show_component_numbers"])
        self.cb_remember.setChecked(self.settings["remember_params"])
        self.cb_applause.setChecked(self.settings["applause"])

    def _save(self) -> None:
        self.settings = self._collect()
        save_settings(self.settings)
        self.closed.emit()

    def _defaults(self) -> None:
        self.settings = dict(DEFAULTS)
        save_settings(self.settings)
        self.closed.emit()
