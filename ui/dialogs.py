from __future__ import annotations

from PyQt6.QtWidgets import QMessageBox, QWidget


def confirm_yes_no(
    parent: QWidget | None,
    *,
    title: str,
    text: str,
    yes_text: str = "Да",
    no_text: str = "Нет",
) -> bool:
    """Единый русский диалог подтверждения."""
    box = QMessageBox(parent)
    box.setIcon(QMessageBox.Icon.Question)
    box.setWindowTitle(title)
    box.setText(text)
    box.setStandardButtons(
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
    )
    yes_btn = box.button(QMessageBox.StandardButton.Yes)
    no_btn = box.button(QMessageBox.StandardButton.No)
    if yes_btn is not None:
        yes_btn.setText(yes_text)
    if no_btn is not None:
        no_btn.setText(no_text)
        box.setDefaultButton(no_btn)
    result = box.exec()
    return result == int(QMessageBox.StandardButton.Yes)

