import tkinter as tk
from collections import deque

class TrendCanvas(tk.Canvas):
    def __init__(self, parent, width=600, height=200, max_points=500, **kwargs):
        super().__init__(parent, width=width, height=height, bg='#1F2833', highlightthickness=0, **kwargs)
        self.max_points = max_points
        self.curves = {}          # name -> {'color': str, 'data': deque}
        self.y_min = 0
        self.y_max = 100
        self._drag_data = {"x": 0, "item": None}  # 用于平移
        self._offset_x = 0        # 平移偏移量
        self._zoom = 1.0          # 缩放因子
        self._redraw_after_id = None
        self.bind("<Configure>", self._on_resize)
        self.bind("<MouseWheel>", self._on_mousewheel)
        self.bind("<Button-4>", self._on_zoom_in)   # Linux 鼠标滚轮
        self.bind("<Button-5>", self._on_zoom_out)
        self.bind("<ButtonPress-1>", self._drag_start)
        self.bind("<B1-Motion>", self._drag_move)

    def add_curve(self, name, color='#45A29E'):
        self.curves[name] = {'color': color, 'data': deque(maxlen=self.max_points)}
        self.update_curve(name, 0)

    def update_curve(self, name, value):
        if name not in self.curves: return
        self.curves[name]['data'].append(value)
        self._schedule_redraw()

    def _schedule_redraw(self):
        if self._redraw_after_id: self.after_cancel(self._redraw_after_id)
        self._redraw_after_id = self.after(50, self._redraw)

    def _redraw(self):
        self.delete('curve')
        w = self.winfo_width()
        h = self.winfo_height()
        if w == 0 or h == 0: return

        # 计算全局 y 范围，考虑缩放
        all_vals = []
        for c in self.curves.values():
            if c['data']:
                all_vals.extend(c['data'])
        if all_vals:
            self.y_min = min(all_vals) - 1
            self.y_max = max(all_vals) + 1

        # 应用缩放（Y轴范围不变，但绘图时乘缩放）
        for name, curve in self.curves.items():
            data = list(curve['data'])
            points = []
            for i, val in enumerate(data):
                # 考虑平移
                x_pos = (i - self._offset_x) * self._zoom
                x = (x_pos / (self.max_points - 1)) * w
                # 限制在可见范围
                if 0 <= x <= w:
                    y = h - ((val - self.y_min) / (self.y_max - self.y_min)) * h
                    points.extend([x, y])
            if len(points) >= 4:
                self.create_line(points, fill=curve['color'], tags='curve', smooth=True)

    def _on_resize(self, event):
        self._redraw()

    def _on_mousewheel(self, event):
        # Windows 鼠标滚轮缩放
        if event.delta > 0:
            self._zoom *= 1.1
        else:
            self._zoom *= 0.9
        self._zoom = max(0.1, min(10, self._zoom))
        self._redraw()

    def _on_zoom_in(self, event):
        self._zoom *= 1.1
        self._redraw()

    def _on_zoom_out(self, event):
        self._zoom *= 0.9
        self._redraw()

    def _drag_start(self, event):
        self._drag_data["x"] = event.x
        self._drag_data["item"] = True

    def _drag_move(self, event):
        dx = event.x - self._drag_data["x"]
        self._offset_x -= dx / self._zoom
        self._drag_data["x"] = event.x
        self._redraw()

    def clear(self):
        for c in self.curves.values():
            c['data'].clear()
        self._redraw()

    import tkinter as tk
    from collections import deque

    class TrendCanvas(tk.Canvas):
        def __init__(self, parent, width=600, height=200, max_points=500, **kwargs):
            super().__init__(parent, width=width, height=height, bg='#1F2833', highlightthickness=0, **kwargs)
            self.max_points = max_points
            self.curves = {}  # name -> {'color': str, 'data': deque}
            self.y_min = 0
            self.y_max = 100
            self._drag_data = {"x": 0, "item": None}
            self._offset_x = 0
            self._zoom = 1.0
            self._redraw_after_id = None
            self.bind("<Configure>", self._on_resize)
            self.bind("<MouseWheel>", self._on_mousewheel)
            self.bind("<Button-4>", self._on_zoom_in)
            self.bind("<Button-5>", self._on_zoom_out)
            self.bind("<ButtonPress-1>", self._drag_start)
            self.bind("<B1-Motion>", self._drag_move)

        def add_curve(self, name, color='#45A29E'):
            if name not in self.curves:
                self.curves[name] = {'color': color, 'data': deque(maxlen=self.max_points)}
            else:
                self.curves[name]['color'] = color  # 更新颜色

        def remove_curve(self, name):
            if name in self.curves:
                del self.curves[name]
                self._redraw()

        def update_curve(self, name, value):
            if name not in self.curves: return
            self.curves[name]['data'].append(value)
            self._schedule_redraw()

        def _schedule_redraw(self):
            if self._redraw_after_id: self.after_cancel(self._redraw_after_id)
            self._redraw_after_id = self.after(50, self._redraw)

        def _redraw(self):
            self.delete('curve')
            w = self.winfo_width()
            h = self.winfo_height()
            if w == 0 or h == 0: return

            all_vals = []
            for c in self.curves.values():
                if c['data']:
                    all_vals.extend(c['data'])
            if all_vals:
                self.y_min = min(all_vals) - 1
                self.y_max = max(all_vals) + 1

            for name, curve in self.curves.items():
                data = list(curve['data'])
                points = []
                for i, val in enumerate(data):
                    x_pos = (i - self._offset_x) * self._zoom
                    x = (x_pos / (self.max_points - 1)) * w
                    if 0 <= x <= w:
                        y = h - ((val - self.y_min) / (self.y_max - self.y_min)) * h
                        points.extend([x, y])
                if len(points) >= 4:
                    self.create_line(points, fill=curve['color'], tags='curve', smooth=True)

        def _on_resize(self, event):
            self._redraw()

        def _on_mousewheel(self, event):
            if event.delta > 0:
                self._zoom *= 1.1
            else:
                self._zoom *= 0.9
            self._zoom = max(0.1, min(10, self._zoom))
            self._redraw()

        def _on_zoom_in(self, event):
            self._zoom *= 1.1
            self._redraw()

        def _on_zoom_out(self, event):
            self._zoom *= 0.9
            self._redraw()

        def _drag_start(self, event):
            self._drag_data["x"] = event.x
            self._drag_data["item"] = True

        def _drag_move(self, event):
            dx = event.x - self._drag_data["x"]
            self._offset_x -= dx / self._zoom
            self._drag_data["x"] = event.x
            self._redraw()

        def clear(self):
            self.curves.clear()
            self._redraw()