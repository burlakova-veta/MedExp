from PyQt5.QtWidgets import QWidget, QVBoxLayout, QLabel


class MetricsPanel(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout()
        self.setLayout(layout)
        self.metrics_label = QLabel("Метрики будут отображены здесь")
        layout.addWidget(self.metrics_label)

    def update_metrics(self, metrics):
        text = "Метрики:\n"
        for key, value in metrics.items():
            text += f"{key}: {value}\n"
        self.metrics_label.setText(text)