#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
🍅 番茄钟 - 圆形钟表风格桌面番茄钟
=====================================
基于 Python tkinter Canvas 构建的圆形钟表式番茄钟。
设计参考：深红番茄外环 + 金色琥珀内圈 + 奶油色背景。
"""

import tkinter as tk
from tkinter import ttk, messagebox
import json
import os
import math
import threading

# ═══════════════════════════════════════════════════════════════════
#  全局配置
# ═══════════════════════════════════════════════════════════════════
SETTINGS_FILE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "pomodoro_settings.json"
)

DEFAULT_SETTINGS = {
    "focus_minutes": 25,
    "short_break_minutes": 5,
    "long_break_minutes": 15,
    "sessions_before_long_break": 4,
    "always_on_top": True,
}

# ═══════════════════════════════════════════════════════════════════
#  配色方案 —— 参考设计：圆形番茄钟
# ═══════════════════════════════════════════════════════════════════
class Colors:
    """基于参考图片提取的配色"""

    # ── 主色调：深番茄红 ──────────────────────────────────────────
    TOMATO_DEEP = "#d82915"      # 深红（时钟外环）
    TOMATO_MID = "#c8311b"       # 中红
    TOMATO_DARK = "#b71c0e"      # 暗红

    # ── 金色/琥珀内圈 ─────────────────────────────────────────────
    GOLD_BRIGHT = "#e7c570"      # 亮金
    GOLD_MID = "#d3ac62"         # 中金
    GOLD_WARM = "#cab165"        # 暖金
    AMBER = "#c98146"            # 琥珀色

    # ── 装饰粉调 ──────────────────────────────────────────────────
    PINK_SOFT = "#f5dedc"        # 柔粉
    PINK_WARM = "#e9aca9"        # 暖粉

    # ── 奶油底色 ──────────────────────────────────────────────────
    CREAM_BG = "#faf7ed"         # 奶油白（主背景）
    CREAM_LIGHT = "#fdfcf6"      # 浅奶油
    WHITE_CARD = "#fefefe"       # 卡片白

    # ── 文字色 ────────────────────────────────────────────────────
    TEXT_DARK = "#3d2010"        # 深棕（标题文字）
    TEXT_MID = "#6b4230"         # 中棕（辅助文字）
    TEXT_LIGHT = "#8b6f5e"       # 浅棕

    # ── 按钮色 ────────────────────────────────────────────────────
    BTN_CREAM = "#f7f0e0"        # 奶油按钮底
    BTN_GOLD = "#e7c570"         # 金色按钮
    BTN_AMBER = "#d3ac62"        # 琥珀按钮


# ═══════════════════════════════════════════════════════════════════
#  提示音
# ═══════════════════════════════════════════════════════════════════
def play_notification_sound():
    """播放系统提示音（后台线程，不阻塞 UI）"""
    try:
        import winsound
        threading.Thread(target=lambda: (
            winsound.MessageBeep(winsound.MB_ICONINFORMATION),
            None
        )).start()
    except ImportError:
        print("\a")


# ═══════════════════════════════════════════════════════════════════
#  主应用
# ═══════════════════════════════════════════════════════════════════
class PomodoroApp(tk.Tk):
    """圆形钟表风格的番茄钟应用"""

    # Canvas 圆形时钟的尺寸常量
    CANVAS_SIZE = 300         # Canvas 宽高（正方形）
    CLOCK_CENTER = 150        # 圆心坐标 (150, 150)
    OUTER_RADIUS = 126        # 外环外半径（深红边框）
    OUTER_INNER_R = 108       # 外环内半径（深红环结束）
    GOLD_RING_OUTER = 106     # 金色环外半径
    GOLD_RING_INNER = 90      # 金色环内半径
    FACE_RADIUS = 88          # 内表面半径（奶油白）

    def __init__(self):
        super().__init__()

        # ── 加载设置 ──────────────────────────────────────────────
        self.settings = self._load_settings()

        # ── 计时器状态 ────────────────────────────────────────────
        self.remaining_seconds = self.settings["focus_minutes"] * 60
        self.total_seconds = self.remaining_seconds
        self.is_running = False
        self.is_paused = False
        self.after_id = None
        self.current_mode = "focus"
        self.completed_sessions = 0

        # ── 窗口设置 ──────────────────────────────────────────────
        self.title("🍅 番茄钟")
        self.geometry("380x520")
        self.resizable(False, False)
        self.configure(bg=Colors.CREAM_BG)
        self.attributes("-topmost", self.settings.get("always_on_top", True))
        self._center_window()

        # ── 构建界面 ──────────────────────────────────────────────
        self._build_ui()
        self._update_display()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ═════════════════════════════════════════════════════════════
    #  设置持久化
    # ═════════════════════════════════════════════════════════════
    def _load_settings(self):
        if os.path.exists(SETTINGS_FILE):
            try:
                with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                return {**DEFAULT_SETTINGS, **saved}
            except (json.JSONDecodeError, IOError):
                pass
        return dict(DEFAULT_SETTINGS)

    def _save_settings(self):
        try:
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(self.settings, f, indent=2, ensure_ascii=False)
        except IOError:
            pass

    def _center_window(self):
        self.update_idletasks()
        w = self.winfo_width()
        h = self.winfo_height()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        self.geometry(f"+{(sw-w)//2}+{(sh-h)//2}")

    def _on_close(self):
        self._save_settings()
        self.destroy()

    # ═════════════════════════════════════════════════════════════
    #  UI 构建
    # ═════════════════════════════════════════════════════════════
    def _build_ui(self):
        """构建圆形钟表风格的界面"""

        # ── 顶部标题 ──────────────────────────────────────────────
        title_frame = tk.Frame(self, bg=Colors.CREAM_BG)
        title_frame.pack(pady=(15, 5))

        tk.Label(
            title_frame,
            text="🍅 番茄钟",
            font=("Microsoft YaHei UI", 16, "bold"),
            fg=Colors.TEXT_DARK,
            bg=Colors.CREAM_BG,
        ).pack()

        # ── 圆形时钟 Canvas ──────────────────────────────────────
        # 用一个 Frame 包裹 Canvas，模拟卡片效果
        canvas_container = tk.Frame(
            self,
            bg=Colors.CREAM_BG,
            highlightbackground="#e8d5c0",
            highlightthickness=0,
        )
        canvas_container.pack(pady=(5, 5))

        self.canvas = tk.Canvas(
            canvas_container,
            width=self.CANVAS_SIZE,
            height=self.CANVAS_SIZE,
            bg=Colors.CREAM_BG,
            highlightthickness=0,
            bd=0,
        )
        self.canvas.pack()

        # 绘制圆形时钟（一次性绘制的静态元素）
        self._draw_clock_face()

        # ── 控制按钮（胶囊形）────────────────────────────────────
        btn_frame = tk.Frame(self, bg=Colors.CREAM_BG)
        btn_frame.pack(pady=(10, 5))

        # 开始按钮 —— 深番茄红，宽胶囊形
        self.start_btn = tk.Button(
            btn_frame,
            text="▶  开始",
            command=self._start_timer,
            font=("Microsoft YaHei UI", 11, "bold"),
            fg="#ffffff",
            bg=Colors.TOMATO_DEEP,
            activebackground=Colors.TOMATO_DARK,
            activeforeground="#ffffff",
            relief=tk.FLAT,
            padx=22, pady=7,
            cursor="hand2", bd=0,
        )
        self.start_btn.pack(side=tk.LEFT, padx=5)

        # 暂停按钮 —— 金色
        self.pause_btn = tk.Button(
            btn_frame,
            text="⏸  暂停",
            command=self._pause_timer,
            font=("Microsoft YaHei UI", 11, "bold"),
            fg="#ffffff",
            bg=Colors.GOLD_MID,
            activebackground=Colors.GOLD_WARM,
            activeforeground="#ffffff",
            relief=tk.FLAT,
            padx=22, pady=7,
            cursor="hand2", bd=0,
            state=tk.DISABLED,
        )
        self.pause_btn.pack(side=tk.LEFT, padx=5)

        # 重置按钮 —— 浅棕
        self.reset_btn = tk.Button(
            btn_frame,
            text="↺  重置",
            command=self._reset_timer,
            font=("Microsoft YaHei UI", 11),
            fg=Colors.TEXT_MID,
            bg=Colors.BTN_CREAM,
            activebackground=Colors.PINK_SOFT,
            activeforeground=Colors.TEXT_DARK,
            relief=tk.FLAT,
            padx=22, pady=7,
            cursor="hand2", bd=0,
        )
        self.reset_btn.pack(side=tk.LEFT, padx=5)

        # ── 模式标签 ──────────────────────────────────────────────
        self.mode_label = tk.Label(
            self,
            text="⏱ 工作中",
            font=("Microsoft YaHei UI", 10),
            fg=Colors.TEXT_MID,
            bg=Colors.CREAM_BG,
        )
        self.mode_label.pack(pady=(5, 2))

        # ── 番茄计数 ──────────────────────────────────────────────
        self.session_label = tk.Label(
            self,
            text="",
            font=("Microsoft YaHei UI", 12),
            fg=Colors.TEXT_DARK,
            bg=Colors.CREAM_BG,
        )
        self.session_label.pack(pady=(0, 8))

        # ── 底部选项 ──────────────────────────────────────────────
        bottom_frame = tk.Frame(self, bg=Colors.CREAM_BG)
        bottom_frame.pack(fill=tk.X, padx=25, pady=(0, 10))

        self.top_var = tk.BooleanVar(
            value=self.settings.get("always_on_top", True)
        )
        top_check = tk.Checkbutton(
            bottom_frame,
            text="📌 窗口置顶",
            variable=self.top_var,
            command=self._toggle_always_on_top,
            font=("Microsoft YaHei UI", 9),
            fg=Colors.TEXT_LIGHT,
            bg=Colors.CREAM_BG,
            selectcolor=Colors.CREAM_BG,
            activebackground=Colors.CREAM_BG,
            activeforeground=Colors.TEXT_DARK,
        )
        top_check.pack(side=tk.LEFT)

        settings_btn = tk.Button(
            bottom_frame,
            text="⚙ 设置",
            command=self._open_settings,
            font=("Microsoft YaHei UI", 9),
            fg=Colors.TEXT_MID,
            bg=Colors.BTN_CREAM,
            activebackground=Colors.GOLD_BRIGHT,
            activeforeground=Colors.TEXT_DARK,
            relief=tk.FLAT,
            padx=10,
            pady=4,
            cursor="hand2",
            bd=0,
        )
        settings_btn.pack(side=tk.RIGHT)

    def _draw_clock_face(self):
        """绘制圆形时钟的静态外观（环、表面等）"""
        c = self.canvas
        cx = self.CLOCK_CENTER
        cy = self.CLOCK_CENTER

        # ── 0. 装饰性粉色圆点（散布在时钟周围）────────────────────
        pink_dots = [
            (cx - self.OUTER_RADIUS - 18, cy - 45, 9),
            (cx + self.OUTER_RADIUS + 18, cy - 40, 10),
            (cx - self.OUTER_RADIUS - 20, cy + 50, 8),
            (cx + self.OUTER_RADIUS + 15, cy + 45, 11),
            (cx - 60, cy - self.OUTER_RADIUS - 18, 7),
            (cx + 55, cy - self.OUTER_RADIUS - 20, 9),
            (cx - 50, cy + self.OUTER_RADIUS + 20, 10),
            (cx + 60, cy + self.OUTER_RADIUS + 16, 8),
            (cx - self.OUTER_RADIUS - 30, cy - 90, 6),
            (cx + self.OUTER_RADIUS + 28, cy - 85, 7),
            (cx - self.OUTER_RADIUS - 25, cy + 95, 6),
            (cx + self.OUTER_RADIUS + 30, cy + 90, 5),
            (cx - 95, cy - self.OUTER_RADIUS - 28, 6),
            (cx + 90, cy - self.OUTER_RADIUS - 25, 7),
        ]
        for dx, dy, r in pink_dots:
            # 柔和粉色圆点
            c.create_oval(
                dx - r, dy - r, dx + r, dy + r,
                fill=Colors.PINK_SOFT,
                outline="",
                tags="static",
            )
            # 小高光
            c.create_oval(
                dx - r + 3, dy - r + 3, dx - r + 5, dy - r + 5,
                fill="#fdf0ef",
                outline="",
                tags="static",
            )

        # ── 1. 外层阴影（微妙的光晕）──────────────────────────────
        c.create_oval(
            cx - self.OUTER_RADIUS - 4,
            cy - self.OUTER_RADIUS - 4,
            cx + self.OUTER_RADIUS + 4,
            cy + self.OUTER_RADIUS + 4,
            fill="",
            outline="#e8d5c0",
            width=2,
            tags="static",
        )

        # ── 2. 深红色外环 ─────────────────────────────────────────
        c.create_oval(
            cx - self.OUTER_RADIUS,
            cy - self.OUTER_RADIUS,
            cx + self.OUTER_RADIUS,
            cy + self.OUTER_RADIUS,
            fill=Colors.TOMATO_DEEP,
            outline=Colors.TOMATO_DARK,
            width=2,
            tags="static",
        )

        # ── 3. 外环内侧亮边（3D 高光效果）────────────────────────
        c.create_oval(
            cx - self.OUTER_INNER_R + 2,
            cy - self.OUTER_INNER_R + 2,
            cx + self.OUTER_INNER_R - 2,
            cy + self.OUTER_INNER_R - 2,
            fill="",
            outline="#e85a4a",
            width=1,
            tags="static",
        )

        # ── 4. 金色琥珀环 ─────────────────────────────────────────
        # 用渐变模拟：先画底色，再叠加高光
        c.create_oval(
            cx - self.GOLD_RING_OUTER,
            cy - self.GOLD_RING_OUTER,
            cx + self.GOLD_RING_OUTER,
            cy + self.GOLD_RING_OUTER,
            fill=Colors.GOLD_BRIGHT,
            outline=Colors.GOLD_MID,
            width=1,
            tags="static",
        )
        # 金色环内侧暗边
        c.create_oval(
            cx - self.GOLD_RING_INNER + 1,
            cy - self.GOLD_RING_INNER + 1,
            cx + self.GOLD_RING_INNER - 1,
            cy + self.GOLD_RING_INNER - 1,
            fill="",
            outline=Colors.GOLD_WARM,
            width=1,
            tags="static",
        )

        # ── 5. 奶油色内面板 ───────────────────────────────────────
        c.create_oval(
            cx - self.FACE_RADIUS,
            cy - self.FACE_RADIUS,
            cx + self.FACE_RADIUS,
            cy + self.FACE_RADIUS,
            fill=Colors.CREAM_LIGHT,
            outline="#f0e8d5",
            width=1,
            tags="static",
        )

        # ── 6. 内面板装饰线（细微纹理）────────────────────────────
        c.create_oval(
            cx - self.FACE_RADIUS + 6,
            cy - self.FACE_RADIUS + 6,
            cx + self.FACE_RADIUS - 6,
            cy + self.FACE_RADIUS - 6,
            fill="",
            outline="#efe4cc",
            width=1,
            tags="static",
        )

        # ── 7. 刻度标记（12 个刻度点，模拟钟表）───────────────────
        for i in range(12):
            angle = math.radians(i * 30 - 90)  # -90 让 0 在顶部
            # 主刻度
            inner_r = self.GOLD_RING_INNER + 5
            outer_r = self.FACE_RADIUS - 1
            x1 = cx + inner_r * math.cos(angle)
            y1 = cy + inner_r * math.sin(angle)
            x2 = cx + outer_r * math.cos(angle)
            y2 = cy + outer_r * math.sin(angle)
            c.create_line(
                x1, y1, x2, y2,
                fill=Colors.GOLD_MID,
                width=2 if i % 3 == 0 else 1,
                tags="static",
            )

        # ── 8. 中心数字时间（初始占位，会被动态更新）─────────────
        self.time_text_id = c.create_text(
            cx, cy - 5,
            text="25:00",
            font=("Consolas", 36, "bold"),
            fill=Colors.TEXT_DARK,
            tags="time_display",
        )

        # 模式小字（在时间下方）
        self.mode_text_id = c.create_text(
            cx, cy + 30,
            text="工作中",
            font=("Microsoft YaHei UI", 10),
            fill=Colors.TEXT_MID,
            tags="time_display",
        )

        # ── 9. 进度弧（初始满圈，后续动态更新）───────────────────
        # 进度弧在最内圈，金色
        self.progress_arc_id = c.create_arc(
            cx - self.GOLD_RING_INNER + 3,
            cy - self.GOLD_RING_INNER + 3,
            cx + self.GOLD_RING_INNER - 3,
            cy + self.GOLD_RING_INNER - 3,
            start=90,          # 12 点钟方向
            extent=0,          # 初始 0 度（表示完成度 0%，即全满）
            style="arc",
            outline=Colors.GOLD_BRIGHT,
            width=4,
            tags="progress",
        )

    def _update_clock(self, minutes, seconds, progress_pct, mode_text):
        """
        更新圆形时钟上的动态元素：
          - 数字时间
          - 模式文字
          - 进度弧
        """
        c = self.canvas

        # 更新时间数字
        time_str = f"{minutes:02d}:{seconds:02d}"
        c.itemconfigure(self.time_text_id, text=time_str)

        # 更新模式文字
        c.itemconfigure(self.mode_text_id, text=mode_text)

        # 更新进度弧
        # 进度从 100% → 0%，对应弧从完整圆 → 消失
        # extent = -(remaining/total) * 360
        extent = -(progress_pct / 100.0) * 360
        c.itemconfigure(self.progress_arc_id, extent=extent)

        # 进度弧颜色：根据模式切换
        if self.current_mode == "focus":
            arc_color = Colors.TOMATO_DEEP
        else:
            arc_color = Colors.GOLD_BRIGHT
        c.itemconfigure(self.progress_arc_id, outline=arc_color)

    # ═════════════════════════════════════════════════════════════
    #  计时逻辑
    # ═════════════════════════════════════════════════════════════
    def _start_timer(self):
        if not self.is_running:
            self.is_running = True
            self.is_paused = False
            self._set_button_states(running=True)
            self._tick()

    def _pause_timer(self):
        if self.is_running:
            self.is_running = False
            self.is_paused = True
            if self.after_id is not None:
                self.after_cancel(self.after_id)
                self.after_id = None
            self._set_button_states(paused=True)

    def _reset_timer(self):
        self.is_running = False
        self.is_paused = False
        if self.after_id is not None:
            self.after_cancel(self.after_id)
            self.after_id = None
        self.remaining_seconds = self._get_mode_seconds()
        self.total_seconds = self.remaining_seconds
        self._set_button_states(reset=True)
        self._update_display()

    def _tick(self):
        if self.is_running and self.remaining_seconds > 0:
            self.remaining_seconds -= 1
            self._update_display()
            self.after_id = self.after(1000, self._tick)
        elif self.remaining_seconds <= 0:
            self._on_timer_finished()

    def _on_timer_finished(self):
        self.is_running = False
        if self.after_id is not None:
            self.after_cancel(self.after_id)
            self.after_id = None

        play_notification_sound()
        self._flash_window()

        finished_mode = self.current_mode

        if self.current_mode == "focus":
            self.completed_sessions += 1
            self._save_completed_count()
            if self.completed_sessions % self.settings["sessions_before_long_break"] == 0:
                self.current_mode = "long_break"
            else:
                self.current_mode = "short_break"
        else:
            self.current_mode = "focus"

        self.remaining_seconds = self._get_mode_seconds()
        self.total_seconds = self.remaining_seconds
        self._set_button_states(reset=True)
        self._update_display()
        self._show_toast(finished_mode)

    def _flash_window(self):
        try:
            self.attributes("-topmost", True)
            self.update()
            self.after(200, lambda: self.attributes("-topmost", self.top_var.get()))
        except Exception:
            pass

    def _show_toast(self, finished_mode):
        messages = {
            "focus": "✅ 太棒了！休息一下吧~",
            "short_break": "☕ 短休息结束，继续加油！",
            "long_break": "🌟 长休息结束，准备好下一个番茄了吗？",
        }
        msg = messages.get(finished_mode, "时间到！")

        toast = tk.Toplevel(self)
        toast.overrideredirect(True)
        toast.attributes("-topmost", True)
        toast.configure(bg=Colors.TEXT_DARK)

        tk.Label(
            toast,
            text=msg,
            font=("Microsoft YaHei UI", 12, "bold"),
            fg="#ffffff",
            bg=Colors.TEXT_DARK,
            padx=25,
            pady=12,
        ).pack()

        self.update_idletasks()
        mx = self.winfo_x()
        my = self.winfo_y() + self.winfo_height() + 5
        toast.update_idletasks()
        tx = mx + (self.winfo_width() - toast.winfo_width()) // 2
        toast.geometry(f"+{tx}+{my}")
        toast.after(3000, toast.destroy)

    # ═════════════════════════════════════════════════════════════
    #  辅助方法
    # ═════════════════════════════════════════════════════════════
    def _get_mode_seconds(self):
        if self.current_mode == "focus":
            return self.settings["focus_minutes"] * 60
        elif self.current_mode == "short_break":
            return self.settings["short_break_minutes"] * 60
        elif self.current_mode == "long_break":
            return self.settings["long_break_minutes"] * 60
        return 25 * 60

    def _get_mode_display(self):
        names = {
            "focus": "工作中",
            "short_break": "短休息",
            "long_break": "长休息",
        }
        return names.get(self.current_mode, "工作中")

    def _get_mode_emoji(self):
        emojis = {
            "focus": "⏱ 工作中",
            "short_break": "☕ 短休息",
            "long_break": "🌟 长休息",
        }
        return emojis.get(self.current_mode, "⏱ 工作中")

    def _update_display(self):
        mins = self.remaining_seconds // 60
        secs = self.remaining_seconds % 60

        # 计算进度百分比
        if self.total_seconds > 0:
            progress = (self.remaining_seconds / self.total_seconds) * 100
        else:
            progress = 0

        # 更新圆形时钟
        self._update_clock(mins, secs, progress, self._get_mode_display())

        # 更新外部模式标签
        self.mode_label.configure(text=self._get_mode_emoji())

        # 更新番茄计数
        self._update_session_display()

    def _update_session_display(self):
        count = self.completed_sessions
        if count > 0:
            tomatoes = "🍅" * min(count, 10)
            if count > 10:
                tomatoes += f" +{count - 10}"
            self.session_label.configure(text=f"已完成: {tomatoes}  ({count}个)")
        else:
            self.session_label.configure(text="准备开始你的第一个番茄 🍅")

    def _set_button_states(self, running=False, paused=False, reset=False):
        if running:
            self.start_btn.configure(state=tk.DISABLED)
            self.pause_btn.configure(state=tk.NORMAL)
            self.reset_btn.configure(state=tk.NORMAL)
        elif paused:
            self.start_btn.configure(state=tk.NORMAL, text="▶  继续")
            self.pause_btn.configure(state=tk.DISABLED)
            self.reset_btn.configure(state=tk.NORMAL)
        elif reset:
            self.start_btn.configure(state=tk.NORMAL, text="▶  开始")
            self.pause_btn.configure(state=tk.DISABLED)
            self.reset_btn.configure(state=tk.NORMAL)

    def _toggle_always_on_top(self):
        on_top = self.top_var.get()
        self.attributes("-topmost", on_top)
        self.settings["always_on_top"] = on_top
        self._save_settings()

    def _save_completed_count(self):
        self.settings["_completed_total"] = (
            self.settings.get("_completed_total", 0) + 1
        )
        self._save_settings()

    def _open_settings(self):
        dialog = SettingsDialog(self, self.settings)
        self.wait_window(dialog)
        if dialog.result:
            self.settings.update(dialog.result)
            self._save_settings()
            if not self.is_running and not self.is_paused:
                self.current_mode = "focus"
                self.remaining_seconds = self._get_mode_seconds()
                self.total_seconds = self.remaining_seconds
                self._update_display()


# ═══════════════════════════════════════════════════════════════════
#  设置对话框
# ═══════════════════════════════════════════════════════════════════
class SettingsDialog(tk.Toplevel):
    """模态设置对话框"""

    def __init__(self, parent, settings):
        super().__init__(parent)
        self.result = None
        self.settings = settings

        self.title("⚙ 设置")
        self.geometry("340x280")
        self.resizable(False, False)
        self.configure(bg=Colors.CREAM_BG)
        self.transient(parent)
        self.grab_set()
        self._center_on_parent(parent)

        # 标题
        tk.Label(
            self,
            text="⚙  番茄钟设置",
            font=("Microsoft YaHei UI", 14, "bold"),
            fg=Colors.TEXT_DARK,
            bg=Colors.CREAM_BG,
        ).pack(pady=(15, 15))

        form = tk.Frame(self, bg=Colors.CREAM_BG)
        form.pack(fill=tk.BOTH, expand=True, padx=20)

        self.focus_var = tk.IntVar(value=settings["focus_minutes"])
        self._add_field(form, "🍅 工作时长 (分钟):", self.focus_var, row=0)

        self.short_var = tk.IntVar(value=settings["short_break_minutes"])
        self._add_field(form, "☕ 短休息时长 (分钟):", self.short_var, row=1)

        self.long_var = tk.IntVar(value=settings["long_break_minutes"])
        self._add_field(form, "🌟 长休息时长 (分钟):", self.long_var, row=2)

        self.sessions_var = tk.IntVar(value=settings["sessions_before_long_break"])
        self._add_field(form, "🔁 长休息间隔 (番茄数):", self.sessions_var, row=3)

        btn_frame = tk.Frame(self, bg=Colors.CREAM_BG)
        btn_frame.pack(pady=(10, 15))

        tk.Button(
            btn_frame, text="取消", command=self.destroy,
            font=("Microsoft YaHei UI", 10),
            bg=Colors.BTN_CREAM, fg=Colors.TEXT_MID,
            relief=tk.FLAT, padx=16, pady=5, cursor="hand2", bd=0,
            activebackground=Colors.PINK_SOFT,
        ).pack(side=tk.LEFT, padx=5)

        tk.Button(
            btn_frame, text="保存", command=self._save,
            font=("Microsoft YaHei UI", 10),
            bg=Colors.TOMATO_DEEP, fg="#ffffff",
            relief=tk.FLAT, padx=16, pady=5, cursor="hand2", bd=0,
            activebackground=Colors.TOMATO_DARK,
        ).pack(side=tk.LEFT, padx=5)

    def _add_field(self, parent, label_text, variable, row):
        tk.Label(
            parent, text=label_text,
            font=("Microsoft YaHei UI", 10),
            fg=Colors.TEXT_DARK, bg=Colors.CREAM_BG, anchor="w",
        ).grid(row=row, column=0, sticky="w", pady=8)

        ttk.Spinbox(
            parent, textvariable=variable,
            from_=1, to=120, width=8,
            font=("Microsoft YaHei UI", 10),
        ).grid(row=row, column=1, sticky="e", pady=8, padx=(10, 0))

    def _center_on_parent(self, parent):
        self.update_idletasks()
        pw, ph = parent.winfo_width(), parent.winfo_height()
        px, py = parent.winfo_x(), parent.winfo_y()
        w, h = self.winfo_width(), self.winfo_height()
        self.geometry(f"+{px+(pw-w)//2}+{py+(ph-h)//2}")

    def _save(self):
        focus = self.focus_var.get()
        short = self.short_var.get()
        long_b = self.long_var.get()
        sessions = self.sessions_var.get()
        if focus < 1 or short < 1 or long_b < 1 or sessions < 1:
            messagebox.showwarning("输入错误", "所有时长必须大于 0 分钟。", parent=self)
            return
        self.result = {
            "focus_minutes": focus,
            "short_break_minutes": short,
            "long_break_minutes": long_b,
            "sessions_before_long_break": sessions,
        }
        self.destroy()


# ═══════════════════════════════════════════════════════════════════
#  入口
# ═══════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    app = PomodoroApp()
    app.mainloop()
