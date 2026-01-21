"""
PySide6 desktop application for generating and visualising a personalised
educational trajectory. Pure Qt Widgets, no web technologies.
"""

from __future__ import annotations

import json
import sys
import os
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from PySide6.QtCore import Qt, QThread, Signal, QObject
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QProgressBar,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
    QGraphicsDropShadowEffect,
    QListView,
    QMessageBox,
    QFrame,
    QDialog,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
)

from PySide6.QtGui import QPainter, QPixmap, QColor, QPen, QIcon

from ml.models.baseline import baseline_edu_model
from ml.models.schemas import EducationPlan, ProgressData, Task, StateAssessment, WarningBlock

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
IMG_DIR = os.path.join(BASE_DIR, "img")

ICON_PATH = os.path.join(IMG_DIR, "icon.svg").replace("\\", "/")
AVATAR_IMG = os.path.join(IMG_DIR, "avatar.png").replace("\\", "/")
MARK_ICON = os.path.join(IMG_DIR, "mark_blue.svg").replace("\\", "/")
GENERATOR_IMG = os.path.join(IMG_DIR, "robot.png").replace("\\", "/")
PROGRESS_IMG = os.path.join(IMG_DIR, "analyze.png").replace("\\", "/")
LOGO_IMG = os.path.join(IMG_DIR, "logo.png").replace("\\", "/")

BG_PATH = os.path.join(BASE_DIR, "img", "bg.png").replace("\\", "/")
print("BG exists:", os.path.exists(BG_PATH))
print("BG path:", BG_PATH)



# ---------------------------------------------------------------------
# Session state
# ---------------------------------------------------------------------
@dataclass
class SessionState:
    user_request: Optional[Dict[str, str]] = None
    plan: Optional[EducationPlan] = None
    progress: Optional[ProgressData] = None
    current_task_index: int = 0
    tasks_status: List[str] = field(default_factory=list)


# ---------------------------------------------------------------------
# Background thread
# ---------------------------------------------------------------------
class PlanGenerationThread(QThread):
    finished = Signal(dict, dict)
    error = Signal(str)

    def __init__(self, user_request: Dict[str, str], parent: QObject | None = None):
        super().__init__(parent)
        self.user_request = user_request

    def run(self) -> None:
        try:
            plan = baseline_edu_model.generate(self.user_request)
            if plan.get("error"):
                raise RuntimeError(plan["error"])

            progress = baseline_edu_model.generate_progress(
                plan=plan,
                user_request=self.user_request,
                grade=self.user_request.get("grade", "")
            )

            self.finished.emit(plan, progress)

        except Exception:
            # fallback demo data
            self.finished.emit({}, {})


# ---------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------
class StartPage(QWidget):
    def __init__(self, main: "MainWindow"):
        super().__init__()
        self.main = main

        root = QVBoxLayout(self)
        root.setAlignment(Qt.AlignTop)
        root.setSpacing(32)

        # --- Логотип ---
        logo = QLabel()
        logo.setAlignment(Qt.AlignCenter)
        pix = QPixmap(LOGO_IMG)
        if not pix.isNull():
            logo.setPixmap(pix.scaledToHeight(64, Qt.SmoothTransformation))
        root.addWidget(logo)

        # --- Заголовки ---
        title = QLabel("Приветствуем вас!")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size: 32px; font-weight: 700;")
        root.addWidget(title)

        subtitle = QLabel("Выберите сервис, который вам нужен:")
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setStyleSheet("font-size: 16px; color: #64748b;")
        root.addWidget(subtitle)

        # --- Карточки ---
        cards = QHBoxLayout()
        cards.setSpacing(32)

        cards.addWidget(
            self.service_card(
                title="Генератор ИТО",
                text="Создание индивидуальных траекторий обучения для достижения целей",
                img_path=GENERATOR_IMG,
                button_text="Создать траекторию",
                callback=lambda: self.main.navigate("form"),
            )
        )

        cards.addWidget(
            self.service_card(
                title="Мониторинг обучения",
                text="Анализ прогресса и адаптация плана обучения на основе обратной связи",
                img_path=PROGRESS_IMG,
                button_text="Мой прогресс",
                callback=lambda: self.main.navigate("progress"),
            )
        )

        root.addLayout(cards)
        root.addStretch()

    def service_card(self, title, text, img_path, button_text, callback):
        card = QWidget()
        card.setObjectName("serviceCard")
        card.setStyleSheet("""
            QWidget#serviceCard {
                background-color: white;
                border-radius: 20px;
            }
        """)

        card.setFixedWidth(380)

        layout = QVBoxLayout(card)
        layout.setAlignment(Qt.AlignTop)
        layout.setSpacing(16)

        # Картинка
        img = QLabel()
        img.setAlignment(Qt.AlignCenter)
        pix = QPixmap(img_path)
        if not pix.isNull():
            img.setPixmap(pix.scaledToWidth(220, Qt.SmoothTransformation))
        layout.addWidget(img)

        # Заголовок
        title_lbl = QLabel(title)
        title_lbl.setAlignment(Qt.AlignCenter)
        title_lbl.setStyleSheet("font-size: 20px; font-weight: 600;")
        layout.addWidget(title_lbl)

        # Описание
        text_lbl = QLabel(text)
        text_lbl.setWordWrap(True)
        text_lbl.setAlignment(Qt.AlignCenter)
        text_lbl.setStyleSheet("color: #475569;")
        layout.addWidget(text_lbl)

        # Растягиваем контент вверх
        layout.addStretch()

        # CTA-кнопка (КЛЮЧЕВОЙ МОМЕНТ)
        btn = QPushButton(button_text)
        btn.setMinimumHeight(48)
        btn.clicked.connect(callback)

        # ЭФФЕКТ ТЕНИ
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(10)
        shadow.setColor(QColor(0, 0, 0, 160))
        shadow.setOffset(0, 4)
        btn.setGraphicsEffect(shadow)

        layout.addWidget(btn)

        return card


class FormPage(QWidget):
    def __init__(self, main: "MainWindow"):
        super().__init__()
        self.main = main

        layout = QVBoxLayout(self)
        title = QLabel("Индивидуальный образовательный план")
        title.setProperty("role", "title")
        title.setAlignment(Qt.AlignCenter)

        subtitle = QLabel(
            "Заполните форму, чтобы создать персонализированную траекторию обучения"
        )
        subtitle.setProperty("role", "subtitle")
        subtitle.setAlignment(Qt.AlignCenter)

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(24)
        form = QFormLayout()
        form.setVerticalSpacing(18)
        form.setHorizontalSpacing(16)

        self.goal = QLineEdit()
        self.interests = QLineEdit()
        self.skills = QLineEdit()
        self.pref = QLineEdit()

        self.grade = QComboBox()
        grade_view = QListView(self)
        self.grade.setView(QListView())  # <-- ДОБАВИТЬ
        self.grade.addItems(["10 класс", "11 класс"])

        self.budget = QComboBox()
        self.budget.setView(QListView())
        self.budget.addItems(["0–2000 ₽", "2000–6000 ₽", "10000–20000 ₽", "от 20000 ₽"])

        self.time = QComboBox()
        self.time.setView(QListView())
        self.time.addItems(["2 часа", "4 часа", "6 часов"])

        form.addRow("Цель:", self.goal)
        form.addRow("Интересы:", self.interests)
        form.addRow("Навыки:", self.skills)
        form.addRow("Предпочтения:", self.pref)
        form.addRow("Класс:", self.grade)
        form.addRow("Бюджет:", self.budget)
        form.addRow("Время:", self.time)

        layout.addLayout(form)
        layout.addSpacing(24)

        btn = QPushButton("Сгенерировать")
        btn.clicked.connect(self.submit)
        btn.setMinimumHeight(52)
        layout.addWidget(btn)

    def submit(self):
        if not self.goal.text().strip():
            QMessageBox.warning(self, "Ошибка", "Цель обязательна")
            return

        req = {
            "goal": self.goal.text(),
            "interests": self.interests.text(),
            "skills": self.skills.text(),
            "learning_preference": self.pref.text(),
            "grade": self.grade.currentText(),
            "budget": self.budget.currentText(),
            "employment": self.time.currentText(),
        }

        self.main.start_generation(req)


class TrajectoryPage(QWidget):
    def __init__(self, main: "MainWindow"):
        super().__init__()
        self.main = main

        self.layout = QVBoxLayout(self)
        self.layout.setSpacing(24)

        title = QLabel("Ваша траектория обучения")
        title.setStyleSheet("font-size: 24px; font-weight: bold;")
        title.setAlignment(Qt.AlignCenter)

        subtitle = QLabel("Персонализированный план на 6 месяцев для достижения вашей цели")
        subtitle.setStyleSheet("font-size: 16px; color: #64748b;")
        subtitle.setAlignment(Qt.AlignCenter)

        self.layout.addWidget(title)
        self.layout.addWidget(subtitle)

        # --- Горизонтальный прогресс по месяцам ---
        self.steps_layout = QHBoxLayout()
        self.steps_layout.setSpacing(16)

        # --- Контейнер для описаний месяцев ---
        # --- Горизонтальная линия + круги по месяцам (СРАЗУ ПОД ЗАГОЛОВКОМ) ---
        self.timeline_layout = QVBoxLayout()
        self.timeline_line = QFrame()
        self.timeline_line.setFrameShape(QFrame.HLine)
        self.timeline_line.setFrameShadow(QFrame.Sunken)
        self.timeline_line.setStyleSheet("color: #94a3b8; background-color: #94a3b8; height: 2px;")
        self.timeline_line.setFixedHeight(2)

        self.timeline_layout.addWidget(self.timeline_line)
        self.timeline_layout.addLayout(self.steps_layout)
        self.layout.addLayout(self.timeline_layout)

        # --- Карточки результата / рисков / ресурсов ---
        self.block_layout = QHBoxLayout()
        self.block_layout.setSpacing(16)
        self.layout.addLayout(self.block_layout)

        # --- Кнопка ---
        self.btn = QPushButton("Мониторинг прогресса")
        self.btn.setMinimumHeight(48)
        self.btn.clicked.connect(self.main.open_progress_page)
        self.layout.addWidget(self.btn, alignment=Qt.AlignRight)

    def create_line(self):
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setFixedHeight(2)
        line.setStyleSheet("background-color: #94a3b8;")
        return line

    def clear_layout(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                self.clear_layout(item.layout())

    def load(self, plan: dict):
        # Очистка старого контента
        for layout in [self.steps_layout, self.block_layout]:
            while layout.count():
                item = layout.takeAt(0)
                if item.widget():
                    item.widget().deleteLater()

        # Очистка временной линии (если нужно пересоздать)
        while self.timeline_layout.count():
            item = self.timeline_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                self.clear_layout(item.layout())

        # --- Этапы по месяцам с кликабельностью ---
        for m in plan.get("plan", []):
            month_num = str(m["month"])

            btn = QPushButton(month_num)
            btn.setFixedSize(48, 48)
            btn.setStyleSheet("""
                QPushButton {
                    background-color: #3b82f6;
                    color: white;
                    border: none;
                    border-radius: 24px;
                    font-weight: bold;
                    font-size: 16px;
                }
            """)

            label = QLabel(f"Месяц {month_num}")
            label.setAlignment(Qt.AlignCenter)

            def show_details(m):
                msg = QMessageBox(self)
                msg.setWindowTitle(f"Месяц {m['month']}")
                msg.setText(f"<b>Фокус:</b> {m['focus']}<br><br><b>Результат:</b> {m['result']}")
                msg.setStyleSheet("""
                    QMessageBox {
                        background-color: white;
                        color: #0f172a;
                        font-size: 14px;
                    }
                    QLabel {
                        color: #0f172a;
                    }
                    QPushButton {
                        background-color: #e2e8f0;
                        padding: 6px 12px;
                        border-radius: 6px;
                    }
                """)
                msg.exec()

            btn.clicked.connect(lambda _, m=m: show_details(m))

            # Вёрстка: круг -> линия -> подпись
            vbox = QVBoxLayout()
            vbox.setAlignment(Qt.AlignHCenter)
            vbox.addWidget(btn)
            vbox.addWidget(label)

            wrapper = QWidget()
            wrapper.setLayout(vbox)
            self.steps_layout.addWidget(wrapper)

        self.timeline_layout.addLayout(self.steps_layout)

        # --- Карточки-кнопки с описанием ---
        def create_card(title, text, icon="ℹ️", is_html=False):
            btn = QPushButton(f"{icon} {title}")
            btn.setMinimumHeight(80)
            btn.setStyleSheet("""
                QPushButton {
                    background-color: #f8fafc;
                    border-radius: 12px;
                    padding: 12px;
                    text-align: left;
                    font-weight: bold;
                }
            """)

            def show_card_details():
                if is_html:
                    dialog = QDialog(self)
                    dialog.setWindowTitle(title)
                    dialog.setStyleSheet("""
                        QDialog {
                            background-color: white;
                        }
                        QLabel {
                            color: #2563eb;  /* насыщенный синий */
                            font-size: 14px;
                        }
                        QPushButton {
                            background-color: #e2e8f0;
                            padding: 6px 12px;
                            border-radius: 6px;
                        }
                    """)

                    layout = QVBoxLayout(dialog)

                    label = QLabel(text)
                    label.setOpenExternalLinks(True)
                    label.setTextInteractionFlags(Qt.TextBrowserInteraction)
                    label.setStyleSheet("""
                        QLabel {
                            font-size: 14px;
                        }
                        a {
                            color: #3b82f6;
                            text-decoration: none;
                            font-weight: 500;
                        }
                        a:hover {
                            text-decoration: underline;
                        }
                    """)
                    layout.addWidget(label)

                    ok_btn = QPushButton("OK")
                    ok_btn.clicked.connect(dialog.accept)
                    layout.addWidget(ok_btn, alignment=Qt.AlignRight)

                    dialog.exec()
                else:
                    msg = QMessageBox(self)
                    msg.setWindowTitle(title)
                    msg.setText(text)
                    msg.setStyleSheet("""
                        QMessageBox {
                            background-color: white;
                            color: #0f172a;
                            font-size: 14px;
                        }
                        QPushButton {
                            background-color: #e2e8f0;
                            padding: 6px 12px;
                            border-radius: 6px;
                        }
                    """)
                    msg.exec()

            btn.clicked.connect(show_card_details)
            return btn

        if "expected_outcome" in plan:
            self.block_layout.addWidget(
                create_card("Ожидаемый результат", plan["expected_outcome"], icon="🎯")
            )

        if "risks_and_tips" in plan:
            self.block_layout.addWidget(
                create_card("Советы и риски", plan["risks_and_tips"], icon="⚠️")
            )

        if "recommended_resources" in plan:
            text = ""
            for res in plan["recommended_resources"]:
                text += f'<a href="{res["link"]}">{res["title"]} ({res["level"]})</a><br>'
            self.block_layout.addWidget(
                create_card("Рекомендуемые ресурсы", text.strip(), icon="📘", is_html=True)
            )

class ProgressPage(QWidget):
    """
    Страница отображения прогресса обучения.

    Использует предоставленный JSON (ProgressData) для построения
    интерфейса: общий прогресс, список задач, прогресс по месяцам,
    оценка состояния, профиль обучающегося и предупреждение.

    Логика взаимодействия упрощена по сравнению с веб-версией,
    однако реализует основные сценарии:
    - просмотр описания и запуск задачи (статус "Начать")
    - завершение задачи (статус "Завершить"), удаление её из списка
    - обновление общего прогресса и помесячного прогресса
    - отображение статической информации о сложности, интересе, комментарии
    """

    def __init__(self, main: "MainWindow"):
        super().__init__()
        self.main = main

        # Массив задач с дополнительным полем status
        self.tasks_data: List[dict] = []
        self.tasks_per_month: int = 3

        # Корневой компоновщик
        root = QVBoxLayout(self)
        root.setSpacing(24)
        root.setAlignment(Qt.AlignTop)

        # ---- Заголовок и информация о цели/сроке/дате ----
        # ---- Заголовок и информация о цели/сроке/дате ----
        header_box = QVBoxLayout()
        header_box.setSpacing(4)

        self.title_lbl = QLabel("Мой прогресс")
        self.title_lbl.setAlignment(Qt.AlignCenter)
        self.title_lbl.setStyleSheet("font-size: 24px; font-weight: 700;")
        header_box.addWidget(self.title_lbl)

        # --- Центрированная строка с целью / сроком / датой ---
        info_container = QWidget()
        info_layout = QHBoxLayout(info_container)
        info_layout.setContentsMargins(0, 0, 0, 0)
        info_layout.setSpacing(16)
        info_layout.setAlignment(Qt.AlignCenter)

        self.goal_lbl = QLabel()
        self.goal_lbl.setStyleSheet("color: #64748b;")

        self.duration_lbl = QLabel("Срок: 6 месяцев")
        self.duration_lbl.setStyleSheet("color: #64748b;")

        self.start_lbl = QLabel()
        self.start_lbl.setStyleSheet("color: #64748b;")

        info_layout.addWidget(self.goal_lbl)
        info_layout.addWidget(self.duration_lbl)
        info_layout.addWidget(self.start_lbl)

        header_box.addWidget(info_container)

        root.addLayout(header_box)

        # ---- Верхний ряд: общий прогресс, список задач, прогресс по месяцам ----
        top_row = QHBoxLayout()
        top_row.setSpacing(16)

        # ----- Общий прогресс -----
        self.progress_card = QFrame()
        self.progress_card.setStyleSheet("background-color: #f8fafc; border-radius: 12px;")
        progress_layout = QVBoxLayout(self.progress_card)
        progress_layout.setSpacing(8)
        progress_layout.setContentsMargins(12, 12, 12, 12)
        progress_layout.setAlignment(Qt.AlignCenter)

        self.progress_circle = CircularProgress()
        progress_layout.addWidget(self.progress_circle)

        self.task_count_lbl = QLabel("0 / 0 задач выполнено")
        self.task_count_lbl.setAlignment(Qt.AlignCenter)
        progress_layout.addWidget(self.task_count_lbl)

        self.pace_lbl = QLabel("Темп: -")
        self.pace_lbl.setAlignment(Qt.AlignCenter)
        progress_layout.addWidget(self.pace_lbl)
        progress_layout.addStretch()

        top_row.addWidget(self.progress_card, 1)

        # ----- Список задач -----
        self.tasks_card = QFrame()
        self.tasks_card.setStyleSheet("background-color: #f8fafc; border-radius: 12px;")
        tasks_layout = QVBoxLayout(self.tasks_card)
        tasks_layout.setSpacing(8)
        tasks_layout.setContentsMargins(12, 12, 12, 12)
        tasks_layout.setAlignment(Qt.AlignTop)

        tasks_title = QLabel("Ближайшие шаги")
        tasks_title.setStyleSheet("font-weight: 600; font-size: 16px;")
        tasks_layout.addWidget(tasks_title)

        # Контейнер со списком задач внутри прокручиваемой области
        self.tasks_scroll = QScrollArea()
        self.tasks_scroll.setWidgetResizable(True)
        self._tasks_container = QWidget()
        self.tasks_vbox = QVBoxLayout(self._tasks_container)
        self.tasks_vbox.setSpacing(8)
        self.tasks_vbox.setAlignment(Qt.AlignTop)
        self.tasks_scroll.setWidget(self._tasks_container)
        tasks_layout.addWidget(self.tasks_scroll)

        top_row.addWidget(self.tasks_card, 1)

        # ----- Прогресс по месяцам -----
        self.months_card = QFrame()
        self.months_card.setStyleSheet("background-color: #f8fafc; border-radius: 12px;")
        months_layout = QVBoxLayout(self.months_card)
        months_layout.setSpacing(8)
        months_layout.setContentsMargins(12, 12, 12, 12)
        months_layout.setAlignment(Qt.AlignTop)

        months_title = QLabel("Мой прогресс по месяцам")
        months_title.setStyleSheet("font-weight: 600; font-size: 16px;")
        months_layout.addWidget(months_title)

        self.months_table = QTableWidget()
        self.months_table.setRowCount(6)
        self.months_table.setColumnCount(2)
        self.months_table.setHorizontalHeaderLabels(["Месяц", "Прогресс"])
        self.months_table.verticalHeader().setVisible(False)
        self.months_table.horizontalHeader().setStretchLastSection(True)
        self.months_table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.Stretch
        )
        self.months_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.months_table.setSelectionMode(QTableWidget.NoSelection)
        self.months_table.setFocusPolicy(Qt.NoFocus)
        # Заполняем названия месяцев
        month_names = ["Янв", "Фев", "Мар", "Апр", "Май", "Июн"]
        for i, name in enumerate(month_names):
            item_month = QTableWidgetItem(name)
            item_month.setFlags(item_month.flags() & ~Qt.ItemIsEditable)
            self.months_table.setItem(i, 0, item_month)
            item_prog = QTableWidgetItem("0%")
            item_prog.setFlags(item_prog.flags() & ~Qt.ItemIsEditable)
            self.months_table.setItem(i, 1, item_prog)
        months_layout.addWidget(self.months_table)

        top_row.addWidget(self.months_card, 1)

        root.addLayout(top_row)

        # ---- Нижний ряд: состояние, профиль, предупреждение ----
        bottom_row = QHBoxLayout()
        bottom_row.setSpacing(16)

        # ----- Оценка состояния -----
        self.state_card = QFrame()
        self.state_card.setStyleSheet("background-color: #f8fafc; border-radius: 12px;")
        state_layout = QVBoxLayout(self.state_card)
        state_layout.setSpacing(8)
        state_layout.setContentsMargins(12, 12, 12, 12)
        state_layout.setAlignment(Qt.AlignTop)
        state_title = QLabel("Оценка состояния")
        state_title.setStyleSheet("font-weight: 600; font-size: 16px;")
        state_layout.addWidget(state_title)
        # список состояния
        self.state_list_widget = QWidget()
        self.state_list_layout = QVBoxLayout(self.state_list_widget)
        self.state_list_layout.setSpacing(4)
        self.state_list_layout.setAlignment(Qt.AlignTop)
        state_layout.addWidget(self.state_list_widget)
        bottom_row.addWidget(self.state_card, 1)

        # ----- Профиль обучающегося -----
        self.profile_card = QFrame()
        self.profile_card.setStyleSheet("background-color: #f8fafc; border-radius: 12px;")
        profile_layout = QVBoxLayout(self.profile_card)
        profile_layout.setSpacing(8)
        profile_layout.setContentsMargins(12, 12, 12, 12)
        profile_layout.setAlignment(Qt.AlignTop)
        profile_title = QLabel("Профиль обучающегося")
        profile_title.setStyleSheet("font-weight: 600; font-size: 16px;")
        profile_layout.addWidget(profile_title)
        self.grade_label = QLabel("")
        self.grade_label.setAlignment(Qt.AlignCenter)
        self.grade_label.setStyleSheet("font-size: 16px;")
        profile_layout.addStretch()
        avatar = QLabel()
        pix = QPixmap(AVATAR_IMG)
        avatar.setPixmap(pix.scaled(48, 48, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        avatar.setAlignment(Qt.AlignCenter)

        profile_layout.addWidget(avatar, alignment=Qt.AlignCenter)
        profile_layout.addWidget(self.grade_label, alignment=Qt.AlignCenter)
        profile_layout.addStretch()
        bottom_row.addWidget(self.profile_card, 1)

        # ----- Предупреждение -----
        self.warning_card = QFrame()
        # красный фон и рамка
        self.warning_card.setStyleSheet(
            "background-color: #fef2f2; border: 1px solid #fecaca; border-radius: 12px;"
        )
        warning_layout = QVBoxLayout(self.warning_card)
        warning_layout.setSpacing(8)
        warning_layout.setContentsMargins(12, 12, 12, 12)
        warning_layout.setAlignment(Qt.AlignTop)
        warning_title = QLabel("Обратите внимание!")
        warning_title.setStyleSheet(
            "font-weight: 600; font-size: 16px; color: #b91c1c; background: transparent; border: none;"
        )
        warning_layout.addWidget(warning_title)

        self.warning_message = QLabel("")
        self.warning_message.setWordWrap(True)
        self.warning_message.setStyleSheet(
            "color: #b91c1c; background: transparent; border: none;"
        )
        warning_layout.addWidget(self.warning_message)
        bottom_row.addWidget(self.warning_card, 1)

        root.addLayout(bottom_row)

        # ---- Кнопка навигации ----
        nav_btn = QPushButton("Общая траектория")
        nav_btn.clicked.connect(lambda: self.main.navigate("trajectory"))
        nav_btn.setMinimumHeight(40)
        root.addWidget(nav_btn, alignment=Qt.AlignRight)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def load(self, progress: Dict[str, any]) -> None:
        """
        Загружает данные прогресса и обновляет интерфейс.

        :param progress: словарь, соответствующий схеме ProgressData
        """
        # Загружаем задачи
        self.tasks_data = []
        tasks = progress.get("tasks", []) or []
        for task in tasks:
            desc = task.get("description") or []
            # Гарантируем, что description — список строк
            if not isinstance(desc, list):
                try:
                    # попытка распарсить, если передана строка JSON
                    import json

                    parsed = json.loads(desc)
                    desc = parsed if isinstance(parsed, list) else []
                except Exception:
                    desc = []
            self.tasks_data.append(
                {
                    "title": task.get("title", ""),
                    "duration_minutes": task.get("duration_minutes", 0),
                    "description": desc,
                    "status": "new",
                }
            )

        # Информация о цели (если доступна в состоянии основного окна)
        goal = ""
        try:
            if self.main and self.main.state and self.main.state.user_request:
                goal = self.main.state.user_request.get("goal", "") or ""
        except Exception:
            goal = ""
        self.goal_lbl.setText(f"Цель: {goal}" if goal else "")

        # Дата начала — текущая дата (не сохраняется между сессиями)
        from datetime import datetime

        d = datetime.now()
        month_names = [
            "января",
            "февраля",
            "марта",
            "апреля",
            "мая",
            "июня",
            "июля",
            "августа",
            "сентября",
            "октября",
            "ноября",
            "декабря",
        ]
        if 1 <= d.month <= 12:
            date_str = f"{d.day} {month_names[d.month - 1]} {d.year}"
        else:
            date_str = f"{d.day}.{d.month}.{d.year}"
        self.start_lbl.setText(f"Начало: {date_str}")

        # Оценка состояния
        # Очищаем предыдущие элементы
        # Оценка состояния
        self._clear_layout(self.state_list_layout)

        state = progress.get("state_assessment", {}) or {}

        # Сложность
        diff = state.get("difficulty")
        if diff is not None:
            self.state_list_layout.addWidget(
                self._state_row(f"Сложность: {diff} / 10")
            )

        # Интерес
        interest = state.get("interest")
        if interest is not None:
            self.state_list_layout.addWidget(
                self._state_row(f"Интерес: {interest} / 10")
            )

        # Комментарий — ТАК ЖЕ, с иконкой mark_blue.svg
        comment = state.get("comment")
        if comment:
            row = self._state_row(f'Комментарий: "{comment}"')

            # включаем перенос строк у текста
            label = row.findChild(QLabel)
            if label:
                label.setWordWrap(True)

            self.state_list_layout.addWidget(row)

        self.state_list_layout.addStretch()

        # Профиль обучающегося (класс/grade)
        grade = progress.get("grade", "")
        self.grade_label.setText(grade)

        # Предупреждение
        warn = progress.get("warning", {}) or {}
        self.warning_message.setText(warn.get("message", ""))

        # Обновляем списки и прогресс
        self.update_tasks_ui()
        self.update_progress_ui()
        self.update_months_table()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _state_row(self, text: str) -> QWidget:
        w = QWidget()
        h = QHBoxLayout(w)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(8)

        icon = QLabel()
        pix = QPixmap(MARK_ICON)
        icon.setPixmap(pix.scaled(10, 10, Qt.KeepAspectRatio, Qt.SmoothTransformation))

        label = QLabel(text)

        h.addWidget(icon)
        h.addWidget(label)
        h.addStretch()
        return w

    def _clear_layout(self, layout: QVBoxLayout) -> None:
        """Удаляет все виджеты из компоновщика."""
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
            elif item.layout() is not None:
                self._clear_layout(item.layout())

    def update_tasks_ui(self) -> None:
        """Перестраивает список текущих задач в соответствии с их статусом и текущим месяцем."""
        # Очищаем контейнер задач
        self._clear_layout(self.tasks_vbox)

        # Подсчитываем количество завершённых задач
        done_count = sum(1 for t in self.tasks_data if t.get("status") == "done")

        # Текущий месяц (0-based)
        current_month = done_count // self.tasks_per_month

        # Индекс диапазона отображаемых задач
        start = current_month * self.tasks_per_month
        end = start + self.tasks_per_month

        tasks_to_show: List[tuple] = []
        for i in range(start, end):
            if i >= len(self.tasks_data):
                break
            t = self.tasks_data[i]
            if t.get("status") != "done":
                tasks_to_show.append((i, t))

        if not tasks_to_show:
            # Отображаем сообщение об отсутствии ближайших шагов
            empty_lbl = QLabel("Нет ближайших шагов")
            empty_lbl.setStyleSheet("color: #64748b;")
            empty_lbl.setAlignment(Qt.AlignCenter)
            self.tasks_vbox.addWidget(empty_lbl)
        else:
            for idx, t in tasks_to_show:
                task_widget = self._create_task_widget(idx, t)
                self.tasks_vbox.addWidget(task_widget)
        self.tasks_vbox.addStretch()

    def _create_task_widget(self, idx: int, task: dict) -> QWidget:
        """Создаёт виджет одной задачи."""
        w = QFrame()
        w.setStyleSheet("background-color: transparent;")
        layout = QHBoxLayout(w)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        # Индикатор
        icon = QLabel()
        pix = QPixmap(MARK_ICON)
        icon.setPixmap(pix.scaled(14, 14, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        icon.setStyleSheet("color: #3b82f6; font-size: 16px;")
        layout.addWidget(icon)
        # Информация о задаче
        info_layout = QVBoxLayout()
        info_layout.setSpacing(2)
        title = QLabel(task.get("title") or "Без названия")
        title.setStyleSheet("font-weight: 600;")
        info_layout.addWidget(title)
        duration = task.get("duration_minutes", 0)
        if duration:
            dur_lbl = QLabel(f"{duration} минут")
            dur_lbl.setStyleSheet("color: #64748b; font-size: 12px;")
            info_layout.addWidget(dur_lbl)
        layout.addLayout(info_layout)
        layout.addStretch()
        # Кнопка действия
        status = task.get("status")
        btn_text = "Начать" if status == "new" else "Завершить"
        action_btn = QPushButton(btn_text)
        action_btn.setMinimumHeight(28)
        action_btn.clicked.connect(lambda _, i=idx: self.on_task_action(i))
        layout.addWidget(action_btn)
        return w

    def on_task_action(self, idx: int) -> None:
        """Обработчик нажатия на кнопку действия задачи."""
        if idx < 0 or idx >= len(self.tasks_data):
            return
        task = self.tasks_data[idx]
        status = task.get("status")
        if status == "new":
            self._open_task_dialog(idx)
        elif status == "started":
            self._complete_task(idx)

    def _open_task_dialog(self, idx: int) -> None:
        """Открывает диалог с описанием шага перед запуском задачи."""
        task = self.tasks_data[idx]
        dialog = QDialog(self)
        dialog.setWindowTitle("Готов к заданию?")
        dialog.setModal(True)
        dialog.setStyleSheet("""
            QDialog {
                background-color: white;
            }
            QLabel {
                color: #0f172a;
            }
        """)
        dlg_layout = QVBoxLayout(dialog)
        dlg_layout.setSpacing(12)
        dlg_layout.setContentsMargins(16, 16, 16, 16)

        header_lbl = QLabel("GPT советует следующие шаги на этом этапе:")
        header_lbl.setStyleSheet("font-weight: 600;")
        dlg_layout.addWidget(header_lbl)

        # Список шагов
        steps = task.get("description") or []
        if not steps:
            no_desc = QLabel("Нет описания")
            dlg_layout.addWidget(no_desc)
        else:
            for step in steps:
                s_lbl = QLabel(f"• {step}")
                s_lbl.setWordWrap(True)
                dlg_layout.addWidget(s_lbl)

        # Доброе напутствие
        footer_lbl = QLabel("Удачи! Всё получится. Ты в теме!")
        footer_lbl.setStyleSheet("color: #64748b; font-size: 12px;")
        dlg_layout.addWidget(footer_lbl)

        # Кнопки
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        cancel_btn = QPushButton("Отмена")
        approve_btn = QPushButton("Одобряю!")
        btn_row.addWidget(cancel_btn)
        btn_row.addWidget(approve_btn)
        dlg_layout.addLayout(btn_row)

        def approve() -> None:
            # Меняем статус на «started»
            task["status"] = "started"
            dialog.accept()
            self.update_tasks_ui()
            self.update_progress_ui()
            self.update_months_table()

        def cancel() -> None:
            dialog.reject()

        approve_btn.clicked.connect(approve)
        cancel_btn.clicked.connect(cancel)
        dialog.exec()

    def _complete_task(self, idx: int) -> None:
        """Помечает задачу как завершённую и обновляет интерфейс."""
        task = self.tasks_data[idx]
        task["status"] = "done"
        # Перерисовываем
        self.update_tasks_ui()
        self.update_progress_ui()
        self.update_months_table()

    def update_progress_ui(self) -> None:
        """Обновляет общий прогресс: процент, счётчик и темп."""
        total = len(self.tasks_data)
        done = sum(1 for t in self.tasks_data if t.get("status") == "done")
        percent = int((done / total) * 100) if total else 0
        self.progress_circle.setValue(percent)
        self.task_count_lbl.setText(f"{done} / {total} задач выполнено")
        # Темп выводим статично, но можно добавить логику оценки
        self.pace_lbl.setText("Темп: В графике")

    def update_months_table(self) -> None:
        """Обновляет таблицу прогресса по месяцам в зависимости от количества завершённых задач."""
        done = sum(1 for t in self.tasks_data if t.get("status") == "done")
        tasks_per_month = self.tasks_per_month
        total_months = 6
        for i in range(total_months):
            if done >= (i + 1) * tasks_per_month:
                percent = 100
            elif (done // tasks_per_month) == i:
                percent = int(((done % tasks_per_month) / tasks_per_month) * 100)
            else:
                percent = 0
            item = self.months_table.item(i, 1)
            if item:
                item.setText(f"{percent}%")

class CircularProgress(QWidget):
    def __init__(self):
        super().__init__()
        self.value = 0
        self.setFixedSize(140, 140)

    def setValue(self, v: int):
        self.value = v
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        rect = self.rect().adjusted(8, 8, -8, -8)

        # фон круга
        painter.setPen(QColor("#e5efff"))
        painter.setBrush(Qt.NoBrush)
        painter.setPen(QColor("#e5efff"))
        painter.drawEllipse(rect)

        # прогресс
        pen = QPen(QColor("#3b82f6"))
        pen.setWidth(8)  # ← ТОЛЩИНА ЛИНИИ
        pen.setCapStyle(Qt.RoundCap)
        painter.setPen(pen)

        painter.drawArc(rect, 90 * 16, -self.value * 360 * 16 // 100)

        # текст
        painter.setPen(QColor("#0f172a"))
        painter.setFont(self.font())
        painter.drawText(self.rect(), Qt.AlignCenter, f"{self.value}%")


# ---------------------------------------------------------------------
# Main window
# ---------------------------------------------------------------------
class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Цифровой наставник")
        self.setWindowIcon(QIcon(ICON_PATH))
        self.resize(900, 700)

        self.state = SessionState()

        self.stack = QStackedWidget()
        self.stack.setAttribute(Qt.WA_TranslucentBackground)
        self.stack.setStyleSheet("background: transparent;")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(80, 80, 80, 80)

        container = QWidget()
        container.setObjectName("overlay")
        container.setStyleSheet("""
            QWidget#overlay {
                background-color: white;
                border-radius: 24px;
            }
        """)

        container_layout = QVBoxLayout(container)
        container_layout.addWidget(self.stack)

        layout.addWidget(container)

        self.pages = {
            "start": StartPage(self),
            "form": FormPage(self),
            "trajectory": TrajectoryPage(self),
            "progress": ProgressPage(self),
        }

        for p in self.pages.values():
            self.stack.addWidget(p)

        self.navigate("start")
        self.thread: Optional[PlanGenerationThread] = None
        self.setObjectName("MainWindow")

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)

        pixmap = QPixmap(BG_PATH)

        if not pixmap.isNull():
            painter.drawPixmap(self.rect(), pixmap)

    def navigate(self, name: str):
        self.stack.setCurrentWidget(self.pages[name])

    def start_generation(self, user_request: Dict[str, str]):
        self.state.user_request = user_request  # ← ВАЖНО
        QMessageBox.information(self, "Генерация", "Идёт генерация плана...")
        self.thread = PlanGenerationThread(user_request)
        self.thread.finished.connect(self.on_generated)
        self.thread.start()

    def on_generated(self, plan: dict, progress: dict):
        self.state.plan = plan
        self.state.progress = progress

        self.pages["trajectory"].load(plan)
        self.navigate("trajectory")

    def open_progress_page(self):
        # Если progress ещё не создан — генерируем
        if self.state.progress is None:
            progress = baseline_edu_model.generate_progress(
                plan=self.state.plan,
                user_request=self.state.user_request,
                grade=self.state.user_request.get("grade", "")
            )
            self.state.progress = progress

        # Загружаем данные в ProgressPage
        self.pages["progress"].load(self.state.progress)

        # Переходим на страницу
        self.navigate("progress")

def apply_global_style(app: QApplication):
    app.setStyleSheet("""
        QWidget {
            font-family: Inter, Segoe UI, Arial;
            font-size: 14px;
            color: #0f172a;
        }

        QLabel {
            font-size: 14px;
        }

        QLabel[role="title"] {
            font-size: 28px;
            font-weight: 700;
            color: #0f172a;
        }

        QLabel[role="subtitle"] {
            font-size: 15px;
            color: #64748b;
        }

        QLineEdit, QTextEdit, QComboBox {
            background-color: #f8fafc;
            border: 1px solid #e2e8f0;
            border-radius: 10px;
            padding: 10px 12px;
            font-size: 14px;
        }

        QLineEdit:focus, QTextEdit:focus, QComboBox:focus {
            border: 1px solid #3b82f6;
            background-color: #ffffff;
        }

        QComboBox::drop-down {
            border: none;
        }

        QPushButton {
            background-color: transparent;
            color: #0f172a; /* тёмный почти-чёрный цвет */
            border: 2px solid #3b82f6; /* синий стильный border */
            border-radius: 12px;
            padding: 14px 20px;
            font-size: 15px;
            font-weight: 600;
        }
        
        QPushButton:hover {
            background-color: rgba(59, 130, 246, 0.1); /* лёгкий синий фон при наведении */
        }
        
        QPushButton:pressed {
            background-color: rgba(59, 130, 246, 0.2); /* чуть насыщеннее при нажатии */
        }
        QComboBox {
            background-color: #ffffff;
            color: #0f172a;
            border: 1px solid #e2e8f0;
            border-radius: 10px;
            padding: 10px 12px;
            font-size: 14px;
        }
        
        QComboBox QAbstractItemView {
            background-color: #ffffff;            /* белый фон */
            color: #0f172a;                       /* тёмный текст */
            selection-background-color: #3b82f6;  /* синий фон при выборе */
            selection-color: white;              /* белый текст выбранного */
            border: 1px solid #e2e8f0;
            border-radius: 8px;
            padding: 4px;
            font-size: 14px;
            outline: none;
        }
        
        QComboBox QListView {
            background-color: #ffffff;
            color: #0f172a;
            font-size: 14px;
            outline: none;
        }
        QListView::item {
            background-color: #ffffff;
            color: #0f172a;
        }
        QMessageBox {
            background-color: #ffffff;   /* Белый фон */
            color: #0f172a;              /* Тёмный текст */
            font-size: 14px;
        }
        
        QMessageBox QLabel {
            color: #0f172a;
            font-size: 14px;
        }
        
        QMessageBox QPushButton {
            background-color: transparent;
            color: #0f172a;
            border: 2px solid #3b82f6;
            border-radius: 8px;
            padding: 8px 14px;
            font-weight: 600;
        }
        
        QMessageBox QPushButton:hover {
            background-color: rgba(59, 130, 246, 0.1);
        }
        
        QMessageBox QPushButton:pressed {
            background-color: rgba(59, 130, 246, 0.2);
        }

    """)




# ---------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------
def main():
    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon(ICON_PATH))
    apply_global_style(app)

    window = MainWindow()
    window.show()

    sys.exit(app.exec())



if __name__ == "__main__":
    main()
