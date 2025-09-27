import sys
import random
from collections import deque
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QComboBox, QSpinBox, QFrame, QHeaderView
)
from PyQt5.QtCore import QTimer, Qt
from PyQt5.QtGui import QFont

# 指令序列生成类
class InstructionGenerator:
    def __init__(self, total_instructions=320):
        self.total_instructions = total_instructions
        self.instructions = self.generate_instructions()

    def generate_instructions(self):
        instructions = []
        m = random.randint(0, self.total_instructions - 1)
        count = 0
        while count < self.total_instructions:
            # 顺序执行
            instructions.append(m)
            count += 1
            if count >= self.total_instructions:
                break
            instructions.append(m + 1 if m + 1 < self.total_instructions else m)
            count += 1
            if count >= self.total_instructions:
                break
            # 跳转到前地址部分
            m1 = random.randint(0, m - 1) if m > 0 else 0
            instructions.append(m1)
            count += 1
            if count >= self.total_instructions:
                break
            instructions.append(m1 + 1 if m1 + 1 < self.total_instructions else m1)
            count += 1
            if count >= self.total_instructions:
                break
            # 跳转到后地址部分
            m2 = random.randint(m1 + 2, self.total_instructions - 1) if (m1 + 2 < self.total_instructions) else self.total_instructions - 1
            instructions.append(m2)
            count += 1
            if count >= self.total_instructions:
                break
            instructions.append(m2 + 1 if m2 + 1 < self.total_instructions else m2)
            count += 1
            if count >= self.total_instructions:
                break
            m = m2  # 下一轮从m2开始
        return instructions[:self.total_instructions]

# 页面置换算法类
class PageReplacement:
    def __init__(self, page_size=10, memory_blocks=4, algorithm='FIFO'):
        self.page_size = page_size
        self.memory_blocks = memory_blocks
        self.algorithm = algorithm
        self.reset()

    def reset(self):
        self.memory = []  # 当前内存中的页号
        self.page_queue = deque()  # FIFO队列
        self.page_stack = []       # LRU栈
        self.page_faults = 0
        self.history = []  # 记录每步的换入换出

    def access(self, address):
        page = address // self.page_size
        fault = False
        out_page = None

        if page not in self.memory:
            fault = True
            self.page_faults += 1
            if len(self.memory) < self.memory_blocks:
                self.memory.append(page)
            else:
                if self.algorithm == 'FIFO':
                    out_page = self.memory.pop(0)
                    self.memory.append(page)
                elif self.algorithm == 'LRU':
                    lru_page = self.page_stack.pop(0)
                    out_page = lru_page
                    self.memory.remove(lru_page)
                    self.memory.append(page)
            # 更新FIFO队列或LRU栈
            if self.algorithm == 'FIFO':
                if page in self.page_queue:
                    self.page_queue.remove(page)
                self.page_queue.append(page)
                if len(self.page_queue) > self.memory_blocks:
                    self.page_queue.popleft()
            elif self.algorithm == 'LRU':
                if page in self.page_stack:
                    self.page_stack.remove(page)
                self.page_stack.append(page)
                if len(self.page_stack) > self.memory_blocks:
                    self.page_stack.pop(0)
        else:
            # 命中，更新LRU栈
            if self.algorithm == 'LRU':
                self.page_stack.remove(page)
                self.page_stack.append(page)
        self.history.append((address, page, fault, out_page))
        return fault, out_page

class MemoryManagement(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Page Replacement Simulator")
        self.resize(1200, 900)
        self.init_ui()
        self.init_simulation()

    def init_ui(self):
        main_layout = QVBoxLayout(self)

        # ======= 顶部：内存块显示 =======
        mem_layout = QHBoxLayout()
        mem_layout.addWidget(QLabel("内存块："))
        self.mem_labels = []
        for i in range(4):
            label = QLabel("--")
            label.setFixedSize(60, 60)
            label.setAlignment(Qt.AlignCenter)
            label.setStyleSheet("QLabel {border: 2px solid #666; border-radius: 8px; font-size: 22px; background: #f0f0f0;}")
            self.mem_labels.append(label)
            mem_layout.addWidget(label)
        main_layout.addLayout(mem_layout)

        # ======= 中部：指令执行历史表格 =======
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["序号", "地址", "页号", "缺页", "换出页"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        main_layout.addWidget(self.table)

        # ======= 底部：操作区 =======
        bottom_layout = QHBoxLayout()
        self.step_btn = QPushButton("单步执行")
        self.run_btn = QPushButton("连续执行")
        self.pause_btn = QPushButton("暂停")
        self.reset_btn = QPushButton("重置")
        bottom_layout.addWidget(self.step_btn)
        bottom_layout.addWidget(self.run_btn)
        bottom_layout.addWidget(self.pause_btn)
        bottom_layout.addWidget(self.reset_btn)

        bottom_layout.addWidget(QLabel("算法："))
        self.algorithm_combo = QComboBox()
        self.algorithm_combo.addItems(["FIFO", "LRU"])
        bottom_layout.addWidget(self.algorithm_combo)

        bottom_layout.addWidget(QLabel("指令数："))
        self.instruction_count = QSpinBox()
        self.instruction_count.setRange(1, 10000)
        self.instruction_count.setValue(320)
        bottom_layout.addWidget(self.instruction_count)

        self.fault_count_label = QLabel("缺页数：0")
        self.fault_rate_label = QLabel("缺页率：0.00%")
        bottom_layout.addWidget(self.fault_count_label)
        bottom_layout.addWidget(self.fault_rate_label)

        main_layout.addLayout(bottom_layout)

        # ======= 底部说明区 =======
        self.info_label = QLabel()
        self.info_label.setWordWrap(True)
        self.info_label.setStyleSheet(
            "QLabel {color: #555; font-size: 20px; border-top: 1px solid #ccc; margin-top: 20px; font-family: 隶书;}"
        )
        self.info_label.setText(
            "项目说明：\n"
            "1.本程序为“请求调页存储管理方式模拟”实验；\n"
            "2.支持FIFO和LRU两种页面置换算法，内存块数为4，每页10条指令，默认作业指令数为320（可自定义）；\n"
            "3.指令访问序列严格按照50%顺序、25%前部、25%后部的原则自动生成；\n"
            "4.支持单步执行、连续执行、暂停和重置；可实时查看缺页数和缺页率。\n"
            "2354171 徐浩然"
        )
        main_layout.addWidget(self.info_label)

        # ======= 事件绑定 =======
        self.step_btn.clicked.connect(self.step_execute)
        self.run_btn.clicked.connect(self.run_execute)
        self.pause_btn.clicked.connect(self.pause_execute)
        self.reset_btn.clicked.connect(self.reset_simulation)
        self.algorithm_combo.currentIndexChanged.connect(self.reset_simulation)
        self.instruction_count.valueChanged.connect(self.reset_simulation)

        self.timer = QTimer()
        self.timer.timeout.connect(self.step_execute)

    def init_simulation(self):
        self.current_index = 0
        self.total_instructions = self.instruction_count.value()
        self.generator = InstructionGenerator(self.total_instructions)
        self.instructions = self.generator.instructions
        self.pager = PageReplacement(
            page_size=10,
            memory_blocks=4,
            algorithm=self.algorithm_combo.currentText()
        )
        self.update_mem_labels()
        self.table.setRowCount(0)
        self.fault_count_label.setText("缺页数：0")
        self.fault_rate_label.setText("缺页率：0.00%")

    def update_mem_labels(self, highlight_idx=None):
        # 更新内存块显示，highlight_idx为刚换入的页的下标
        for i in range(4):
            if i < len(self.pager.memory):
                self.mem_labels[i].setText(str(self.pager.memory[i]))
                if highlight_idx is not None and i == highlight_idx:
                    self.mem_labels[i].setStyleSheet("QLabel {border: 2px solid #f00; border-radius: 8px; font-size: 22px; background: #ffe0e0;}")
                else:
                    self.mem_labels[i].setStyleSheet("QLabel {border: 2px solid #666; border-radius: 8px; font-size: 22px; background: #f0f0f0;}")
            else:
                self.mem_labels[i].setText("--")
                self.mem_labels[i].setStyleSheet("QLabel {border: 2px solid #666; border-radius: 8px; font-size: 22px; background: #f0f0f0;}")

    def update_status(self):
        faults = self.pager.page_faults
        total = self.current_index if self.current_index > 0 else 1
        rate = faults / total * 100
        self.fault_count_label.setText(f"缺页数：{faults}")
        self.fault_rate_label.setText(f"缺页率：{rate:.2f}%")

    def step_execute(self):
        if self.current_index >= len(self.instructions):
            self.timer.stop()
            return
        addr = self.instructions[self.current_index]
        page = addr // 10
        fault, out_page = self.pager.access(addr)
        # 更新内存块显示，若缺页则高亮新换入的页
        highlight_idx = None
        if fault:
            highlight_idx = self.pager.memory.index(page)
        self.update_mem_labels(highlight_idx)
        # 添加到历史表格
        row = self.table.rowCount()
        self.table.insertRow(row)
        self.table.setItem(row, 0, QTableWidgetItem(str(self.current_index + 1)))
        self.table.setItem(row, 1, QTableWidgetItem(str(addr)))
        self.table.setItem(row, 2, QTableWidgetItem(str(page)))
        self.table.setItem(row, 3, QTableWidgetItem("是" if fault else "否"))
        self.table.setItem(row, 4, QTableWidgetItem("" if out_page is None else str(out_page)))
        # 滚动到最新一行
        self.table.scrollToBottom()
        self.update_status()
        self.current_index += 1

    def run_execute(self):
        self.timer.start(80)  # 每80ms执行一次

    def pause_execute(self):
        self.timer.stop()

    def reset_simulation(self):
        self.timer.stop()
        self.init_simulation()
        self.current_index = 0

# 设置全局字体
app_font = QFont("隶书", 14)
QApplication.setFont(app_font)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MemoryManagement()
    window.show()
    sys.exit(app.exec_())