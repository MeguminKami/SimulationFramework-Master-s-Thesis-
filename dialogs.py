import sys
import math
import json
import time
import csv
import os
import openpyxl
import pandas as pd
import numpy as np
import matplotlib as plt
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *
from statistics_func import fit_normal
from logic import *

# ----------------------------------------------------------------------------
# AddEditElementDialog: Dialog to add or edit element templates
# ----------------------------------------------------------------------------
class AddEditElementDialog(QDialog):
    def __init__(self, parent=None, element_data=None):
        super().__init__(parent)
        self.setWindowTitle("Add/Edit Element")
        self.resize(600, 400)
        self.element_data = element_data

        # Main layout
        self.layout = QFormLayout(self)

        # Element class input (always present)
        self.class_combo = QComboBox(self)
        self.class_combo.addItems(["Process", "Conveyor", "Buffer", "Source", "Target", "Operator"])
        if element_data and "element_class" in element_data:
            index = self.class_combo.findText(element_data["element_class"])
            if index >= 0:
                self.class_combo.setCurrentIndex(index)
        self.layout.addRow("Element Class:", self.class_combo)

        # Connect class dropdown to update form
        self.class_combo.currentIndexChanged.connect(self.update_form_for_class)

        # Create the initial form based on the selected class
        self.update_form_for_class()

        default_font = QApplication.font()
        scaled_font = QFont(default_font)
        scaled_font.setPointSizeF(default_font.pointSizeF() * 1.3)
        self.setFont(scaled_font)

    def create_label_with_tooltip(self, text, tooltip):
        """Create a label with hover tooltip"""
        label = QLabel(text)
        label.setToolTip(tooltip)
        label.setMouseTracking(True)
        label.setStyleSheet("QLabel { color: #333; } QLabel:hover { color: #0066cc; }")

        # Override event handling to ensure tooltips work
        def enterEvent(event):
            QToolTip.showText(event.globalPos(), tooltip)
            label.setStyleSheet("QLabel { color: #0066cc; }")

        def leaveEvent(event):
            QToolTip.hideText()
            label.setStyleSheet("QLabel { color: #333; }")

        label.enterEvent = enterEvent
        label.leaveEvent = leaveEvent

        return label

    def remove_all_rows(self):
        # Remove all rows except the first one (Element Class)
        while self.layout.rowCount() > 1:
            self.layout.removeRow(1)

    def update_form_for_class(self):
        # First remove all existing form rows
        self.remove_all_rows()

        # Now add the rows based on selected class
        selected_class = self.class_combo.currentText()

        # Common row for all classes
        self.create_name_row()

        # Class specific rows
        if selected_class == "Source":
            self.create_output_row()
        elif selected_class == "Target":
            self.create_input_row()
            self.create_loading_time_row()
        elif selected_class == "Operator":
            self.create_skill_level_row()
            self.create_fatigue_factor_row()
            self.create_hourly_operation_cost_row()
        elif selected_class == "Buffer":
            self.create_io_row()
            self.create_capacity_row()
            self.create_loading_time_row()
        elif selected_class == "Conveyor":
            self.create_io_row()
            self.create_capacity_row()
            self.create_process_time_row()
            self.create_loading_time_row()
        elif selected_class == "Process":
            self.create_io_row()
            self.create_operation_mode_row()
            self.create_operator_time_row()
            self.create_process_time_row()
            self.create_loading_time_row()
            self.create_error_rate_row()
            self.create_mtbf_row()
            self.create_mttr_row()
            self.create_mtbm_row()
            self.create_tslm_row()
            self.create_mtm_row()

            # Update visibility based on current mode
            self.update_operator_time_visibility(self.operation_mode_combo.currentText())

        # Image selection (common for all)
        self.create_image_row()

        # Always add buttons at the bottom
        self.create_buttons_row()

    def create_operator_time_row(self):
        self.operator_time_row = QWidget()
        operator_time_layout = QFormLayout(self.operator_time_row)
        operator_time_layout.setContentsMargins(0, 0, 0, 0)

        self.operator_time_spin = QSpinBox()
        self.operator_time_spin.setRange(0, 30)
        self.operator_time_spin.setSuffix("s")
        self.operator_time_spin.setValue(0)
        if self.element_data and "operator_time" in self.element_data:
            self.operator_time_spin.setValue(self.element_data["operator_time"])

        label = self.create_label_with_tooltip("Operator Time:",
                                               "Time the operator spends on this Process per operation (seconds)")
        operator_time_layout.addRow(label, self.operator_time_spin)

        self.layout.addRow("", self.operator_time_row)
        # Hide by default, will be shown/hidden based on operation mode
        self.operator_time_row.setVisible(False)

    def update_operator_time_visibility(self, mode):
        if hasattr(self, 'operator_time_row'):
            # Show operator time field only for semi-auto mode
            self.operator_time_row.setVisible(mode == "semi-auto")

    def create_name_row(self):
        self.name_edit = QLineEdit(self)
        if self.element_data and "name" in self.element_data:
            self.name_edit.setText(self.element_data["name"])
        self.layout.addRow("Element Name:", self.name_edit)

    def create_input_row(self):
        self.input_spin = QSpinBox(self)
        self.input_spin.setRange(1, 10)
        self.input_spin.setValue(1)
        if self.element_data and "io" in self.element_data:
            parts = self.element_data["io"].split("|")
            if len(parts) >= 1:
                try:
                    self.input_spin.setValue(int(parts[0]))
                except ValueError:
                    pass
        self.layout.addRow("Input Connectors:", self.input_spin)

    def create_output_row(self):
        self.output_spin = QSpinBox(self)
        self.output_spin.setRange(1, 10)
        self.output_spin.setValue(1)
        if self.element_data and "io" in self.element_data:
            parts = self.element_data["io"].split("|")
            if len(parts) >= 2:
                try:
                    self.output_spin.setValue(int(parts[1]))
                except ValueError:
                    pass
        self.layout.addRow("Output Connectors:", self.output_spin)

    def create_io_row(self):
        self.io_container = QWidget()
        io_layout = QHBoxLayout(self.io_container)
        io_layout.setContentsMargins(0, 0, 0, 0)

        self.input_spin = QSpinBox(self)
        self.input_spin.setRange(1, 10)
        self.input_spin.setValue(1)

        self.output_spin = QSpinBox(self)
        self.output_spin.setRange(1, 10)
        self.output_spin.setValue(1)

        if self.element_data and "io" in self.element_data:
            parts = self.element_data["io"].split("|")
            if len(parts) >= 1:
                try:
                    self.input_spin.setValue(int(parts[0]))
                except ValueError:
                    pass
            if len(parts) >= 2:
                try:
                    self.output_spin.setValue(int(parts[1]))
                except ValueError:
                    pass

        io_layout.addWidget(QLabel("Inputs:"))
        io_layout.addWidget(self.input_spin)
        io_layout.addWidget(QLabel("Outputs:"))
        io_layout.addWidget(self.output_spin)

        self.layout.addRow("I/O Connectors:", self.io_container)

    def create_operation_mode_row(self):
        self.operation_mode_combo = QComboBox(self)
        self.operation_mode_combo.addItems(["automatic", "manual", "semi-auto"])
        if self.element_data and "operation_mode" in self.element_data:
            index = self.operation_mode_combo.findText(self.element_data["operation_mode"])
            if index >= 0:
                self.operation_mode_combo.setCurrentIndex(index)

        self.operation_mode_combo.currentTextChanged.connect(self.update_operator_time_visibility)

        label = self.create_label_with_tooltip("Operation Mode:",
                                               "How the Process is operated (automatic, manual, or semi-automatic)")
        self.layout.addRow(label, self.operation_mode_combo)

    def create_process_time_row(self):
        self.process_time_container = QWidget()
        time_layout = QHBoxLayout(self.process_time_container)
        time_layout.setContentsMargins(0, 0, 0, 0)

        self.process_time_mu_spin = QDoubleSpinBox(self)
        self.process_time_mu_spin.setRange(0, 300)
        self.process_time_mu_spin.setSuffix("s")
        self.process_time_mu_spin.setDecimals(1)
        self.process_time_mu_spin.setValue(5.0)

        self.process_time_sigma_spin = QDoubleSpinBox(self)
        self.process_time_sigma_spin.setRange(0, 50)
        self.process_time_sigma_spin.setSuffix("s")
        self.process_time_sigma_spin.setDecimals(2)
        self.process_time_sigma_spin.setValue(1.0)

        if self.element_data:
            if "process_time_mu" in self.element_data:
                self.process_time_mu_spin.setValue(self.element_data["process_time_mu"])
            if "process_time_sigma" in self.element_data:
                self.process_time_sigma_spin.setValue(self.element_data["process_time_sigma"])

        import_btn = QPushButton("Import")
        import_btn.clicked.connect(self.import_process_time)

        time_layout.addWidget(QLabel("μ:"))
        time_layout.addWidget(self.process_time_mu_spin)
        time_layout.addWidget(QLabel("σ:"))
        time_layout.addWidget(self.process_time_sigma_spin)
        time_layout.addWidget(import_btn)

        label = self.create_label_with_tooltip("Process Time:",
                                               "Normal distribution parameters for processing time (μ=mean, σ=standard deviation)")
        self.layout.addRow(label, self.process_time_container)

    def create_mtbf_row(self):
        self.mtbf_spin = QSpinBox(self)
        self.mtbf_spin.setRange(0, 10000)
        self.mtbf_spin.setSuffix(" hours")
        self.mtbf_spin.setValue(0)

        if self.element_data and "mtbf" in self.element_data:
            self.mtbf_spin.setValue(self.element_data["mtbf"])

        label = self.create_label_with_tooltip("MTBF:", "Mean Time Between Failures (hours)")
        self.layout.addRow(label, self.mtbf_spin)

    def create_mttr_row(self):
        self.mttr_spin = QSpinBox(self)
        self.mttr_spin.setRange(0, 24)
        self.mttr_spin.setSuffix(" hours")
        self.mttr_spin.setValue(0)

        if self.element_data and "mttr" in self.element_data:
            self.mttr_spin.setValue(self.element_data["mttr"])

        label = self.create_label_with_tooltip("MTTR:", "Mean Time To Repair (hours)")
        self.layout.addRow(label, self.mttr_spin)

    def create_mtbm_row(self):
        self.mtbm_spin = QSpinBox(self)
        self.mtbm_spin.setRange(0, 8760)  # Up to 1 year in hours
        self.mtbm_spin.setSuffix(" hours")
        self.mtbm_spin.setValue(0)  # Default 30 days

        if self.element_data and "mtbm" in self.element_data:
            self.mtbm_spin.setValue(self.element_data["mtbm"])

        label = self.create_label_with_tooltip("MTBM:", "Mean Time Between Maintenance (hours)")
        self.layout.addRow(label, self.mtbm_spin)

    def create_tslm_row(self):
        self.tslm_spin = QSpinBox(self)
        self.tslm_spin.setRange(0, 8760)  # Up to 1 year in hours
        self.tslm_spin.setSuffix(" hours")
        self.tslm_spin.setValue(0)

        if self.element_data and "tslm" in self.element_data:
            self.tslm_spin.setValue(self.element_data["tslm"])

        label = self.create_label_with_tooltip("TSLM:", "Time Since Last Maintenance (hours)")
        self.layout.addRow(label, self.tslm_spin)

    def create_mtm_row(self):
        self.mtm_spin = QSpinBox(self)
        self.mtm_spin.setRange(0, 72)  # Up to 3 days
        self.mtm_spin.setSuffix(" hours")
        self.mtm_spin.setValue(0)

        if self.element_data and "mtm" in self.element_data:
            self.mtm_spin.setValue(self.element_data["mtm"])

        label = self.create_label_with_tooltip("MTM:", "Mean Time for Maintenance (hours)")
        self.layout.addRow(label, self.mtm_spin)

    def create_loading_time_row(self):
        self.loading_time_container = QWidget()
        time_layout = QHBoxLayout(self.loading_time_container)
        time_layout.setContentsMargins(0, 0, 0, 0)

        self.loading_time_mu_spin = QDoubleSpinBox(self)
        self.loading_time_mu_spin.setRange(0, 30)
        self.loading_time_mu_spin.setSuffix("s")
        self.loading_time_mu_spin.setDecimals(1)
        self.loading_time_mu_spin.setValue(0.0)

        self.loading_time_sigma_spin = QDoubleSpinBox(self)
        self.loading_time_sigma_spin.setRange(0, 10)
        self.loading_time_sigma_spin.setSuffix("s")
        self.loading_time_sigma_spin.setDecimals(2)
        self.loading_time_sigma_spin.setValue(0.0)

        if self.element_data:
            if "loading_time_mu" in self.element_data:
                self.loading_time_mu_spin.setValue(self.element_data["loading_time_mu"])
            if "loading_time_sigma" in self.element_data:
                self.loading_time_sigma_spin.setValue(self.element_data["loading_time_sigma"])

        import_btn = QPushButton("Import")
        import_btn.clicked.connect(self.import_loading_time)

        time_layout.addWidget(QLabel("μ:"))
        time_layout.addWidget(self.loading_time_mu_spin)
        time_layout.addWidget(QLabel("σ:"))
        time_layout.addWidget(self.loading_time_sigma_spin)
        time_layout.addWidget(import_btn)

        label = self.create_label_with_tooltip("Loading Time:",
                                               "Normal distribution parameters for loading time (μ=mean, σ=standard deviation)")
        self.layout.addRow(label, self.loading_time_container)


    def create_error_rate_row(self):
        self.error_rate_spin = QDoubleSpinBox(self)
        self.error_rate_spin.setFixedHeight(28)
        self.error_rate_spin.setRange(0, 100)
        self.error_rate_spin.setSingleStep(0.01)
        self.error_rate_spin.setDecimals(2)
        self.error_rate_spin.setSuffix("%")
        self.error_rate_spin.setValue(0)
        if self.element_data and "error_rate" in self.element_data:
            self.error_rate_spin.setValue(self.element_data["error_rate"])

        label = self.create_label_with_tooltip("Error Rate:",
                                               "Probability of processing errors (0% to 100%)")
        self.layout.addRow(label, self.error_rate_spin)

    def create_setup_time_row(self):
        self.setup_time_spin = QSpinBox(self)
        self.setup_time_spin.setRange(0, 300)
        self.setup_time_spin.setSuffix("s")
        self.setup_time_spin.setValue(0)
        if self.element_data and "setup_time" in self.element_data:
            self.setup_time_spin.setValue(self.element_data["setup_time"])

        label = self.create_label_with_tooltip("Setup Time:",
                                               "Time required to prepare the Process before operation (seconds)")
        self.layout.addRow(label, self.setup_time_spin)

    def create_implementation_cost_row(self):
        self.implementation_cost_spin = QSpinBox(self)
        self.implementation_cost_spin.setRange(0, 1000000)
        self.implementation_cost_spin.setSuffix(" €")
        self.implementation_cost_spin.setValue(0)
        if self.element_data and "implementation_cost" in self.element_data:
            self.implementation_cost_spin.setValue(self.element_data["implementation_cost"])

        label = self.create_label_with_tooltip("Implementation Cost:",
                                               "One-time cost to purchase and install this Process (€)")
        self.layout.addRow(label, self.implementation_cost_spin)

    def create_hourly_operation_cost_row(self):
        self.hourly_operation_cost_spin = QDoubleSpinBox(self)
        self.hourly_operation_cost_spin.setFixedHeight(28)
        self.hourly_operation_cost_spin.setRange(0, 10000)
        self.hourly_operation_cost_spin.setDecimals(2)
        self.hourly_operation_cost_spin.setSuffix(" €/h")
        self.hourly_operation_cost_spin.setValue(0.0)
        if self.element_data and "hourly_operation_cost" in self.element_data:
            self.hourly_operation_cost_spin.setValue(self.element_data["hourly_operation_cost"])

        label = self.create_label_with_tooltip("Hourly Operation Cost:", "Cost per hour of operation (€/hour)")
        self.layout.addRow(label, self.hourly_operation_cost_spin)

    def create_skill_level_row(self):
        self.skill_level_spin = QSpinBox(self)
        self.skill_level_spin.setRange(1, 5)
        self.skill_level_spin.setValue(1)
        if self.element_data and "skill_level" in self.element_data:
            self.skill_level_spin.setValue(self.element_data["skill_level"])

        label = self.create_label_with_tooltip("Skill Level:",
                                               "Required skill level for this operator (1=Beginner, 5=Expert)")
        self.layout.addRow(label, self.skill_level_spin)

    def create_fatigue_factor_row(self):
        self.fatigue_factor_spin = QDoubleSpinBox(self)
        self.fatigue_factor_spin.setFixedHeight(28)
        self.fatigue_factor_spin.setRange(0.0, 1.0)
        self.fatigue_factor_spin.setSingleStep(0.1)
        self.fatigue_factor_spin.setDecimals(1)
        self.fatigue_factor_spin.setValue(0.0)
        if self.element_data and "fatigue_factor" in self.element_data:
            self.fatigue_factor_spin.setValue(self.element_data["fatigue_factor"])

        label = self.create_label_with_tooltip("Fatigue Factor:",
                                               "Rate at which operator becomes tired (0.0=No fatigue, 1.0=High fatigue)")
        self.layout.addRow(label, self.fatigue_factor_spin)

    def create_image_row(self):
        self.image_container = QWidget()
        image_layout = QHBoxLayout(self.image_container)
        image_layout.setContentsMargins(0, 0, 0, 0)

        self.image_path_edit = QLineEdit(self)
        self.image_path_edit.setReadOnly(True)

        if self.element_data and "image_filename" in self.element_data:
            self.image_path_edit.setText(self.element_data["image_filename"])

        browse_assets_btn = QPushButton("Browse Assets")
        browse_assets_btn.clicked.connect(self.browse_assets)

        browse_system_btn = QPushButton("Browse System")
        browse_system_btn.clicked.connect(self.browse_system)

        image_layout.addWidget(self.image_path_edit)
        image_layout.addWidget(browse_assets_btn)
        image_layout.addWidget(browse_system_btn)

        label = self.create_label_with_tooltip("Image:", "Icon image file for this element")
        self.layout.addRow(label, self.image_container)

    def create_buttons_row(self):
        btn_layout = QHBoxLayout()
        save_btn = QPushButton("Save")
        save_btn.clicked.connect(self.accept)
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(save_btn)
        btn_layout.addWidget(cancel_btn)
        self.layout.addRow("", btn_layout)

    def create_capacity_row(self):
        self.capacity_spin = QSpinBox(self)
        self.capacity_spin.setRange(1, 100)
        self.capacity_spin.setValue(11)

        if self.element_data and "capacity" in self.element_data:
            self.capacity_spin.setValue(self.element_data["capacity"])

        label = self.create_label_with_tooltip("Capacity:", "Maximum number of items this element can hold")
        self.layout.addRow(label, self.capacity_spin)

    def browse_assets(self):
        assets_dir = os.path.join("assets", "images")
        if not os.path.exists(assets_dir):
            os.makedirs(assets_dir)

        filename, _ = QFileDialog.getOpenFileName(
            self, "Select Image", assets_dir, "Image Files (*.png *.jpg *.jpeg *.gif *.bmp)"
        )
        if filename:
            # Store only the relative path from assets/images
            base_dir = os.path.normpath(os.path.join(os.getcwd(), "assets", "images"))
            rel_path = os.path.relpath(filename, base_dir)
            self.image_path_edit.setText(rel_path)

    def browse_system(self):
        filename, _ = QFileDialog.getOpenFileName(
            self, "Select Image", "", "Image Files (*.png *.jpg *.jpeg *.gif *.bmp)"
        )
        if filename:
            # Copy the file to assets/images if not already there
            assets_dir = os.path.join("assets", "images")
            if not os.path.exists(assets_dir):
                os.makedirs(assets_dir)

            target_file = os.path.join(assets_dir, os.path.basename(filename))
            if not os.path.samefile(filename, target_file) if os.path.exists(target_file) else True:
                import shutil
                shutil.copy2(filename, target_file)

            # Store only the file name
            self.image_path_edit.setText(os.path.basename(filename))

    def get_element_data(self):
        element_data = {
            "name": self.name_edit.text(),
            "element_class": self.class_combo.currentText(),
            "image_filename": os.path.basename(self.image_path_edit.text()),
        }

        # Add class-specific data
        element_class = self.class_combo.currentText()

        if element_class == "Source":
            element_data["io"] = f"0|{self.output_spin.value()}"
        elif element_class == "Target":
            element_data["io"] = f"{self.input_spin.value()}|0"
            if hasattr(self, 'loading_time_mu_spin') and hasattr(self, 'loading_time_sigma_spin'):
                element_data["loading_time_mu"] = self.loading_time_mu_spin.value()
                element_data["loading_time_sigma"] = self.loading_time_sigma_spin.value()
        elif element_class == "Operator":
            element_data["io"] = "OP"
            if hasattr(self, 'skill_level_spin'):
                element_data["skill_level"] = self.skill_level_spin.value()
            if hasattr(self, 'fatigue_factor_spin'):
                element_data["fatigue_factor"] = self.fatigue_factor_spin.value()
            if hasattr(self, 'hourly_operation_cost_spin'):
                element_data["hourly_operation_cost"] = self.hourly_operation_cost_spin.value()
        elif element_class == "Buffer":
            element_data["io"] = f"{self.input_spin.value()}|{self.output_spin.value()}"
            if hasattr(self, 'capacity_spin'):
                element_data["capacity"] = self.capacity_spin.value()
            if hasattr(self, 'loading_time_mu_spin') and hasattr(self, 'loading_time_sigma_spin'):
                element_data["loading_time_mu"] = self.loading_time_mu_spin.value()
                element_data["loading_time_sigma"] = self.loading_time_sigma_spin.value()
        elif element_class == "Conveyor":
            element_data["io"] = f"{self.input_spin.value()}|{self.output_spin.value()}"
            if hasattr(self, 'capacity_spin'):
                element_data["capacity"] = self.capacity_spin.value()
            if hasattr(self, 'process_time_mu_spin') and hasattr(self, 'process_time_sigma_spin'):
                element_data["process_time_mu"] = self.process_time_mu_spin.value()
                element_data["process_time_sigma"] = self.process_time_sigma_spin.value()
            if hasattr(self, 'loading_time_mu_spin') and hasattr(self, 'loading_time_sigma_spin'):
                element_data["loading_time_mu"] = self.loading_time_mu_spin.value()
                element_data["loading_time_sigma"] = self.loading_time_sigma_spin.value()
        elif element_class == "Process":
            element_data["io"] = f"{self.input_spin.value()}|{self.output_spin.value()}"
            if hasattr(self, 'operation_mode_combo'):
                element_data["operation_mode"] = self.operation_mode_combo.currentText()
            if hasattr(self, 'operator_time_spin'):
                element_data["operator_time"] = self.operator_time_spin.value()
            if hasattr(self, 'process_time_mu_spin') and hasattr(self, 'process_time_sigma_spin'):
                element_data["process_time_mu"] = self.process_time_mu_spin.value()
                element_data["process_time_sigma"] = self.process_time_sigma_spin.value()
            if hasattr(self, 'loading_time_mu_spin') and hasattr(self, 'loading_time_sigma_spin'):
                element_data["loading_time_mu"] = self.loading_time_mu_spin.value()
                element_data["loading_time_sigma"] = self.loading_time_sigma_spin.value()
            if hasattr(self, 'error_rate_spin'):
                element_data["error_rate"] = self.error_rate_spin.value() / 100.0
            if hasattr(self, 'mtbf_spin'):
                element_data["mtbf"] = self.mtbf_spin.value()
            if hasattr(self, 'mttr_spin'):
                element_data["mttr"] = self.mttr_spin.value()
            if hasattr(self, 'mtbm_spin'):
                element_data["mtbm"] = self.mtbm_spin.value()
            if hasattr(self, 'tslm_spin'):
                element_data["tslm"] = self.tslm_spin.value()
            if hasattr(self, 'mtm_spin'):
                element_data["mtm"] = self.mtm_spin.value()

        return element_data

    def accept(self):
        if self.validate_fields():
            super().accept()

    def validate_fields(self):
        if not self.name_edit.text().strip():
            QMessageBox.warning(self, "Validation Error", "Element name is required")
            return False

        if not self.image_path_edit.text().strip():
            QMessageBox.warning(self, "Validation Error", "Image is required")
            return False

        # Only check process times if the current element class has them
        element_class = self.class_combo.currentText()
        if element_class in ["Process", "Conveyor"] and hasattr(self, 'min_process_time_spin') and hasattr(self,
                                                                                                           'max_process_time_spin'):
            min_time = self.min_process_time_spin.value()
            max_time = self.max_process_time_spin.value()
            if min_time > max_time:
                QMessageBox.warning(self, "Validation Error", "Minimum process time cannot be greater than maximum")
                return False

        return True

    def import_process_time(self):
        dialog = DataImportDialog(self, "Process Time Data Import")
        if dialog.exec_() == QDialog.Accepted:
            mu, sigma = dialog.get_data()
            self.process_time_mu_spin.setValue(mu)
            self.process_time_sigma_spin.setValue(sigma)


    def import_loading_time(self):
        dialog = DataImportDialog(self, "Loading Time Data Import")
        if dialog.exec_() == QDialog.Accepted:
            mu,sigma = dialog.get_data()
            self.loading_time_mu_spin.setValue(mu)
            self.loading_time_sigma_spin.setValue(sigma)


# ----------------------------------------------------------------------------
# ADataImportDialog: Dialog to import data from text input or file
# ----------------------------------------------------------------------------
class DataImportDialog(QDialog):
    def __init__(self, parent=None, title="Data Import"):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(400, 300)
        layout = QVBoxLayout(self)

        # Data input area
        self.text_edit = QTextEdit()
        self.text_edit.setPlaceholderText("Paste numeric data here...")
        layout.addWidget(self.text_edit)

        # Buttons
        btn_layout = QHBoxLayout()

        paste_btn = QPushButton("Paste from Clipboard")
        paste_btn.clicked.connect(self.paste_from_clipboard)
        btn_layout.addWidget(paste_btn)

        ok_btn = QPushButton("OK")
        ok_btn.clicked.connect(self.accept)
        btn_layout.addWidget(ok_btn)

        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)


        layout.addLayout(btn_layout)
        self.setLayout(layout)

    def paste_from_clipboard(self):
        clipboard = QApplication.clipboard()
        text = clipboard.text()
        if text:
            self.text_edit.setPlainText(text)

    def get_data(self):
        text = self.text_edit.toPlainText().strip()
        tokens = text.replace(",", ".").split()
        values = []
        invalid = []
        for tok in tokens:
            try:
                if not float(tok) < 0:
                    values.append(float(tok))
            except ValueError:
                invalid.append(tok)

        return fit_normal(values)

# ----------------------------------------------------------------------------
# LogsPoup: Popup to display logs
# ----------------------------------------------------------------------------
class LogPopup(QDialog):
    def __init__(self, log_filename, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Simulation Log")
        self.setWindowFlags(Qt.Window | Qt.WindowMinMaxButtonsHint | Qt.WindowCloseButtonHint)
        layout = QVBoxLayout(self)
        text_edit = QTextEdit(self)
        text_edit.setReadOnly(True)
        try:
            with open(log_filename, "r", encoding="utf-8") as f:
                text_edit.setText(f.read())
        except Exception as e:
            text_edit.setText(f"Error opening log file: {e}")
        layout.addWidget(text_edit)
        self.resize(900, 400)


# ----------------------------------------------------------------------------
# SpreadsheetPopup: Popup to display a spreadsheet-like table
# ----------------------------------------------------------------------------
class SpreadsheetPopup(QDialog):
    def __init__(self, csv_filename, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Spreadsheet View")
        self.setWindowFlags(Qt.Window | Qt.WindowMinMaxButtonsHint | Qt.WindowCloseButtonHint)
        self.show()
        layout = QVBoxLayout(self)

        # Top section with filters
        filter_layout = QHBoxLayout()

        self.filters = {}  # Store filters by column name
        self.filter_widgets = {}  # Store widgets by column name

        # Will be populated after loading CSV
        self.headers = []
        self.content = []
        self.line_ids = []
        self.sort_column = None
        self.sort_order = Qt.AscendingOrder

        self.resize(900, 400)
        self.load_csv_file(csv_filename)

        # Dynamically create filters for ID and NODE if present
        for col in ["ID", "NODE"]:
            if col in self.headers:
                col_filter_layout = QVBoxLayout()
                col_filter_layout.addWidget(QLabel(f"{col}:"))
                combo = CheckableComboBox()
                combo.selectionChanged.connect(self.apply_filters)
                col_filter_layout.addWidget(combo)
                filter_layout.addLayout(col_filter_layout)
                self.filters[col] = combo
                self.filter_widgets[col] = col_filter_layout

        # Export button
        export_btn = QPushButton("Export to Excel")
        export_btn.clicked.connect(self.export_to_excel)
        filter_layout.addWidget(export_btn)

        layout.addLayout(filter_layout)

        # Table
        self.table = QTableWidget(self)
        self.table.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.table.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.table.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QTableWidget.DoubleClicked | QTableWidget.SelectedClicked)
        self.table.setSelectionMode(QTableWidget.ContiguousSelection)
        layout.addWidget(self.table)

        self.display_table(self.content)
        self.populate_filters()

        # Connect header click for sorting
        self.table.horizontalHeader().sectionClicked.connect(self.handle_header_click)

    def load_csv_file(self, filename):
        try:
            with open(filename, 'r', encoding='utf-8') as file:
                reader = csv.reader(file)
                self.headers = next(reader)  # Primeira linha como cabeçalhos
                self.content = []

                # Adiciona linha ID oculta se não existir
                if "_LINE_ID" not in self.headers:
                    self.headers.append("_LINE_ID")

                line_id = 0
                for row in reader:
                    # Processa cada valor da linha para arredondar números
                    processed_row = []
                    for value in row:
                        # Tenta converter para float e arredondar
                        try:
                            float_value = float(value)
                            # Arredonda para 2 casas decimais
                            rounded_value = round(float_value, 2)
                            processed_row.append(str(rounded_value))
                        except (ValueError, TypeError):
                            # Não é um número, mantém como está
                            processed_row.append(value)

                    # Adiciona o ID da linha
                    if len(processed_row) < len(self.headers):
                        processed_row.append(str(line_id))

                    self.content.append(processed_row)
                    line_id += 1

                # Extrai os IDs únicos para filtros (se existir coluna ID)
                if "ID" in self.headers:
                    id_index = self.headers.index("ID")
                    self.line_ids = sorted(set(row[id_index] for row in self.content))
        except Exception as e:
            self.headers = ["Error"]
            self.content = [["Error loading CSV: " + str(e)]]
            self.line_ids = []

    def display_table(self, rows):
        visible_headers = [h for h in self.headers if h != "_LINE_ID"]
        self.table.setColumnCount(len(visible_headers))
        self.table.setRowCount(len(rows))
        labels = []
        for idx, h in enumerate(visible_headers):
            arrow = ""
            if self.sort_column is not None and h == self.sort_column:
                arrow = " ↑" if self.sort_order == Qt.AscendingOrder else " ↓"
            labels.append(h + arrow)
        self.table.setHorizontalHeaderLabels(labels)
        for i, row in enumerate(rows):
            col_idx = 0
            for j, h in enumerate(self.headers):
                if h == "_LINE_ID":
                    continue
                item = QTableWidgetItem(row[j])
                self.table.setItem(i, col_idx, item)
                col_idx += 1
        self.table.resizeColumnsToContents()

    def populate_filters(self):
        if not self.headers or not self.content:
            return
        for col, combo in self.filters.items():
            idx = self.headers.index(col) if col in self.headers else -1
            if idx >= 0:
                unique_vals = sorted(set(row[idx] for row in self.content))
                for val in unique_vals:
                    combo.addItem(val)

    def apply_filters(self):
        if not self.headers or not self.content:
            return
        filtered = self.content
        for col, combo in self.filters.items():
            selected = combo.get_checked_items()
            idx = self.headers.index(col) if col in self.headers else -1
            if idx >= 0 and selected:
                filtered = [row for row in filtered if row[idx] in selected]
        self.display_table(filtered)

    def handle_header_click(self, logicalIndex):
        visible_headers = [h for h in self.headers if h != "_LINE_ID"]
        if logicalIndex >= len(visible_headers):
            return
        col_name = visible_headers[logicalIndex]
        if col_name not in ("ID", "PROCESS_TIME"):
            return
        # Toggle sort order if same column
        if self.sort_column == col_name:
            self.sort_order = Qt.DescendingOrder if self.sort_order == Qt.AscendingOrder else Qt.AscendingOrder
        else:
            self.sort_column = col_name
            self.sort_order = Qt.AscendingOrder
        self.sort_and_display()

    def sort_and_display(self):
        if not self.sort_column:
            self.display_table(self.content)
            return
        col_idx = self.headers.index(self.sort_column)
        line_id_idx = self.headers.index("_LINE_ID")

        def id_sort_key(val):
            parts = val.split('.')
            out = []
            for p in parts:
                if p.isdigit():
                    out.append(f"{int(p):010d}")
                else:
                    out.append(p)
            return tuple(out)

        def sort_key(row):
            if self.sort_column == "ID":
                return (id_sort_key(row[col_idx]), int(row[line_id_idx]))
            try:
                main = float(row[col_idx])
            except Exception:
                main = row[col_idx]
            return (main, int(row[line_id_idx]))

        reverse = self.sort_order == Qt.DescendingOrder
        sorted_rows = sorted(self.content, key=sort_key, reverse=reverse)
        self.display_table(sorted_rows)

    def export_to_excel(self):
        # Export visible table to Excel
        path, _ = QFileDialog.getSaveFileName(self, "Export to Excel", "", "Excel Files (*.xlsx)")
        if not path:
            return
        import openpyxl
        wb = openpyxl.Workbook()
        ws = wb.active
        visible_headers = [h for h in self.headers if h != "_LINE_ID"]
        ws.append(visible_headers)
        for row in range(self.table.rowCount()):
            ws.append([self.table.item(row, col).text() if self.table.item(row, col) else "" for col in
                       range(self.table.columnCount())])
        wb.save(path)


# ----------------------------------------------------------------------------
# CheckableComboBox: New combo box with checkable items
# ----------------------------------------------------------------------------
class CheckableComboBox(QComboBox):
    selectionChanged = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setEditable(True)
        self.lineEdit().setReadOnly(True)
        self.setModel(QStandardItemModel(self))
        self.view().pressed.connect(self.handle_item_pressed)
        self.lineEdit().setPlaceholderText("Selecione opções...")
        self.view().setMinimumWidth(200)

    def handle_item_pressed(self, index):
        item = self.model().itemFromIndex(index)
        if item.checkState() == Qt.Checked:
            item.setCheckState(Qt.Unchecked)
        else:
            item.setCheckState(Qt.Checked)

        self.update_text()
        self.selectionChanged.emit()
        self.view().setCurrentIndex(index)

    def update_text(self):

        checked_count = 0
        total_count = self.model().rowCount()

        for i in range(total_count):
            if self.model().item(i).checkState() == Qt.Checked:
                checked_count += 1

        if checked_count == 0:
            self.lineEdit().setText("None selections")
        elif checked_count == total_count:
            self.lineEdit().setText("All selected")
        else:
            self.lineEdit().setText(f"Selected: {checked_count}/{total_count}")

    def addItem(self, text, data=None):
        item = QStandardItem(text)
        item.setCheckState(Qt.Checked)
        item.setCheckable(True)
        if data is not None:
            item.setData(data)
        self.model().appendRow(item)
        self.update_text()

    def get_checked_items(self):
        checked_items = []
        for i in range(self.model().rowCount()):
            item = self.model().item(i)
            if item.checkState() == Qt.Checked:
                checked_items.append(item.text())
        return checked_items


# ----------------------------------------------------------------------------
# FlowPopup: Popup to display completed pieces flow
# ----------------------------------------------------------------------------
class FlowPopup(QDialog):
    def __init__(self, flows, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Completed Pieces Flow")
        self.setWindowFlags(Qt.Window | Qt.WindowMinMaxButtonsHint | Qt.WindowCloseButtonHint)
        self.resize(600, 400)

        layout = QVBoxLayout(self)

        # Header with summary
        summary_label = QLabel(f"Total Completed Pieces: {len(flows)}")
        summary_label.setStyleSheet("font-weight: bold; font-size: 14px; margin-bottom: 10px;")
        layout.addWidget(summary_label)

        # Table to display flows
        self.table = QTableWidget(self)
        self.table.setColumnCount(2)
        self.table.setHorizontalHeaderLabels(["Piece ID", "Completion Order"])
        self.table.setRowCount(len(flows))

        # Populate table
        for i, piece in enumerate(flows):
            piece_item = QTableWidgetItem(str(piece))
            order_item = QTableWidgetItem(str(i + 1))

            self.table.setItem(i, 0, piece_item)
            self.table.setItem(i, 1, order_item)

        self.table.resizeColumnsToContents()
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        layout.addWidget(self.table)

        # Export button
        export_btn = QPushButton("Export to Excel")
        export_btn.clicked.connect(self.export_to_excel)
        layout.addWidget(export_btn)

    def export_to_excel(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export Flow to Excel", "", "Excel Files (*.xlsx)")
        if not path:
            return

        import openpyxl
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Completed Pieces Flow"

        # Headers
        ws.append(["Piece ID", "Completion Order"])

        # Data
        for row in range(self.table.rowCount()):
            piece_id = self.table.item(row, 0).text()
            order = self.table.item(row, 1).text()
            ws.append([piece_id, order])

        wb.save(path)
        QMessageBox.information(self, "Export Complete", f"Flow data exported to {path}")


# ----------------------------------------------------------------------------
# SimulationPopup: New combo box with checkable items
# ---------------------------------------------------------------------------
class SimulationPopup(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Simulation Parameters")
        self.resize(400, 250)
        layout = QFormLayout(self)

        # Time parameters with unit selection
        time_widget = QWidget()
        time_layout = QHBoxLayout(time_widget)
        time_layout.setContentsMargins(0, 0, 0, 0)

        self.time_value_spin = QSpinBox()
        self.time_value_spin.setRange(1, 10000)
        self.time_value_spin.setValue(60)

        self.time_unit_combo = QComboBox()
        self.time_unit_combo.addItems(["Minutes", "Hours", "Days"])
        self.time_unit_combo.setCurrentIndex(1)  # Default to Hours
        self.time_unit_combo.currentIndexChanged.connect(self.on_time_unit_changed)

        time_layout.addWidget(self.time_value_spin)
        time_layout.addWidget(self.time_unit_combo)

        layout.addRow("Simulation Time:", time_widget)

        # Turns per day and hours per turn (initially hidden)
        self.turns_widget = QWidget()
        turns_layout = QFormLayout(self.turns_widget)
        turns_layout.setContentsMargins(0, 0, 0, 0)

        self.turns_per_day_spin = QSpinBox()
        self.turns_per_day_spin.setRange(1, 10)
        self.turns_per_day_spin.setValue(2)

        self.hours_per_turn_spin = QSpinBox()
        self.hours_per_turn_spin.setRange(1, 12)
        self.hours_per_turn_spin.setValue(8)

        turns_layout.addRow("Turns per Day:", self.turns_per_day_spin)
        turns_layout.addRow("Hours per Turn:", self.hours_per_turn_spin)

        layout.addRow("", self.turns_widget)
        self.turns_widget.setVisible(False)  # Initially hidden

        # Financial parameters
        self.implementation_cost_spin = QDoubleSpinBox()
        self.implementation_cost_spin.setRange(0, 100000000)
        self.implementation_cost_spin.setDecimals(2)
        self.implementation_cost_spin.setSuffix(" €")
        self.implementation_cost_spin.setValue(0.00)

        self.unit_profit_spin = QDoubleSpinBox()
        self.unit_profit_spin.setRange(0, 1000000)
        self.unit_profit_spin.setDecimals(2)
        self.unit_profit_spin.setSuffix(" €")
        self.unit_profit_spin.setValue(10.00)

        layout.addRow("Implementation Cost:", self.implementation_cost_spin)
        layout.addRow("Unit Profit (PPC):", self.unit_profit_spin)

        # Buttons
        btn_layout = QHBoxLayout()
        ok_btn = QPushButton("OK")
        ok_btn.clicked.connect(self.accept)
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(ok_btn)
        btn_layout.addWidget(cancel_btn)
        layout.addRow("", btn_layout)

        # Initialize state
        self.on_time_unit_changed(self.time_unit_combo.currentIndex())

    def on_time_unit_changed(self, index):
        # Show/hide turns per day and hours per turn when "Days" is selected
        is_days = (index == 2)  # 2 is the index of "Days"
        self.turns_widget.setVisible(is_days)

        # Adjust spinbox limits and suffix based on selected unit
        if index == 0:  # Minutes
            self.time_value_spin.setRange(1, 10000)
            self.time_value_spin.setSuffix(" minutes")
        elif index == 1:  # Hours
            self.time_value_spin.setRange(1, 1000)
            self.time_value_spin.setSuffix(" hours")
        else:  # Days
            self.time_value_spin.setRange(1, 365)
            self.time_value_spin.setSuffix(" days")

    def get_params(self):
        # Calculate total simulation time in seconds
        time_unit = self.time_unit_combo.currentIndex()
        time_value = self.time_value_spin.value()

        if time_unit == 0:  # Minutes
            total_seconds = time_value * 60
        elif time_unit == 1:  # Hours
            total_seconds = time_value * 3600
        else:  # Days
            turns_per_day = self.turns_per_day_spin.value()
            hours_per_turn = self.hours_per_turn_spin.value()
            total_seconds = time_value * turns_per_day * hours_per_turn * 3600

        return {
            "totalSeconds": total_seconds,
            "implementationCost": self.implementation_cost_spin.value(),
            "unitProfit": self.unit_profit_spin.value(),
            "timeUnit": self.time_unit_combo.currentText(),
            "timeValue": time_value,
            "turnsPerDay": self.turns_per_day_spin.value() if time_unit == 2 else None,
            "hoursPerTurn": self.hours_per_turn_spin.value() if time_unit == 2 else None
        }


# ----------------------------------------------------------------------------
# KPIAnalysisDialog: Simulation KPI Analysis Dashboard
# ---------------------------------------------------------------------------
class KPIAnalysisDialog(QDialog):
    def __init__(
            self,
            filename: str,
            ppc: float,
            implementation_cost: float,
            simulation_time_sec: float,
            nodes=None,
            parent=None
    ):
        super().__init__(parent)
        self.filename = filename
        self.nodes = nodes
        self.ppc = ppc
        self.implementation_cost = implementation_cost
        self.sim_time_sec = simulation_time_sec
        self.sim_time_h = simulation_time_sec / 3600.0

        self.setWindowTitle("Production KPI Dashboard")
        self.resize(1200, 800)

        # Set modern style
        self.setStyleSheet("""
            QDialog {
                background-color: #f5f5f7;
            }
            QTabWidget::pane {
                border: 1px solid #cccccc;
                border-radius: 4px;
                background-color: white;
            }
            QTabBar::tab {
                background-color: #e0e0e5;
                border: 1px solid #b8b8b8;
                border-bottom: none;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
                padding: 8px 16px;
                margin-right: 2px;
            }
            QTabBar::tab:selected {
                background-color: white;
                border-bottom: 2px solid #2a6ea6;
            }
            QTableWidget {
                gridline-color: #d0d0d0;
                background-color: white;
                selection-background-color: #e7f0fa;
                selection-color: #000000;
            }
            QHeaderView::section {
                background-color: #f0f0f0;
                padding: 6px;
                border: 1px solid #d0d0d0;
                font-weight: bold;
            }
        """)

        # Load and compute all KPIs
        self._load_data()
        self._compute_summary()
        self._compute_node_performance()
        self._compute_financials()

        # Build the UI
        self._setup_ui()

    def export_to_csv(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Export Process Data to CSV", "", "CSV Files (*.csv)"
        )
        if not path:
            return

        # Ensure file has .csv extension
        if not path.endswith('.csv'):
            path += '.csv'

        with open(path, 'w', newline='') as file:
            writer = csv.writer(file)

            # Write headers
            headers = ["Node", "Avg Time (s)", "Min Time (s)", "Max Time (s)",
                       "Throughput (pcs/h)", "Utilization (%)"]
            writer.writerow(headers)

            # Write node stats
            for node, stats in self.node_stats.items():
                writer.writerow([
                    node,
                    f"{stats['avg']:.2f}",
                    f"{stats['min']:.2f}",
                    f"{stats['max']:.2f}",
                    f"{stats['throughput']:.2f}",
                    f"{stats['utilization']:.2f}"
                ])

        QMessageBox.information(self, "Export Complete", f"Process data exported to {path}")

    def _load_data(self):
        # Read and prepare the piece log
        self.df = pd.read_csv(self.filename)
        self.df['CYCLE_TIME'] = pd.to_numeric(self.df['CYCLE_TIME'], errors='coerce')
        # Sorted unique piece IDs
        self.piece_ids = sorted(self.df['ID'].unique())

    def _compute_summary(self):
        # Total and completed pieces (assume all are completed)
        self.total_pieces = len(self.piece_ids)
        self.completed_pieces = self.total_pieces

        # Avg cycle time across pieces
        max_times = []
        for pid in self.piece_ids:
            piece = self.df[self.df['ID'] == pid].sort_values('CYCLE_TIME')
            if not piece.empty:
                max_times.append(piece['CYCLE_TIME'].iloc[-1])
        self.avg_cycle_time = (sum(max_times) / len(max_times)) if max_times else 0.0

        # Overall throughput (pieces/hour)
        self.overall_throughput = (
            self.completed_pieces / self.sim_time_h
            if self.sim_time_h > 0 else 0.0
        )

    def _compute_node_performance(self):
        # Determine node sequence from first piece
        first_piece = (
            self.df[self.df['ID'] == self.piece_ids[0]]
            .sort_values('CYCLE_TIME')
        )
        self.node_sequence = list(pd.unique(first_piece['NODE']))

        # Collect durations for each node
        raw_durations = {node: [] for node in self.node_sequence}
        for pid in self.piece_ids:
            piece = (
                self.df[self.df['ID'] == pid]
                .sort_values('CYCLE_TIME')
            )
            for node in self.node_sequence:
                node_events = piece[piece['NODE'] == node]
                starts = node_events[node_events['COMMENT'] == 'In']
                ends = node_events[node_events['COMMENT'] == 'Out']
                if not starts.empty and not ends.empty:
                    dt = ends['CYCLE_TIME'].iloc[0] - starts['CYCLE_TIME'].iloc[0]
                    raw_durations[node].append(dt)

        # Sum of all avg durations for utilization calculation
        total_avg_sum = sum(
            sum(v) / len(v) for v in raw_durations.values() if v
        )

        # Build stats for nodes with data
        self.node_stats = {}
        for node, durations in raw_durations.items():
            if not durations:
                continue
            avg_t = sum(durations) / len(durations)
            min_t = min(durations)
            max_t = max(durations)
            throughput = len(durations) / self.sim_time_h if self.sim_time_h > 0 else 0.0
            utilization = (
                avg_t / total_avg_sum * 100
                if total_avg_sum > 0 else 0.0
            )
            self.node_stats[node] = {
                'avg': avg_t,
                'min': min_t,
                'max': max_t,
                'throughput': throughput,
                'utilization': utilization
            }

    def _compute_financials(self):
        # Operator costs per hour and in total
        operators = [n for n in self.nodes if isinstance(n, Operator)]
        self.operator_costs = {}
        self.total_operator_cost = 0.0
        for op in operators:
            hourly = op.properties['hourly_cost']
            cost = hourly * self.sim_time_h
            self.operator_costs[op.id] = cost
            self.total_operator_cost += cost

        # Revenue and profit
        self.revenue = self.completed_pieces * self.ppc
        self.profit = (
                self.revenue - self.total_operator_cost - self.implementation_cost
        )

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)

        # Header with logo and title
        header = QWidget()
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(0, 0, 0, 15)

        # Title
        title = QLabel("Production Performance Analysis")
        title.setStyleSheet("""
            font-size: 22px;
            font-weight: bold;
            color: #2a6ea6;
        """)
        header_layout.addWidget(title)
        header_layout.addStretch()

        # Simulation info
        sim_info = QLabel(f"Simulation time: {self.sim_time_h:.1f} hours")
        sim_info.setStyleSheet("color: #666666;")
        header_layout.addWidget(sim_info)

        main_layout.addWidget(header)

        # Tabs
        tabs = QTabWidget()
        self.summary_tab = QWidget()
        self.node_tab = QWidget()
        self.financial_tab = QWidget()
        tabs.addTab(self.summary_tab, "📊 Dashboard")
        tabs.addTab(self.node_tab, "⚙️ Process Analytics")
        tabs.addTab(self.financial_tab, "💰 Financial Results")
        main_layout.addWidget(tabs)

        self._init_summary_tab()
        self._init_node_tab()
        self._init_financial_tab()

        # Footer with export button
        footer = QWidget()
        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(0, 10, 0, 0)

        export_btn = QPushButton("Export to Excel")
        export_btn.setStyleSheet("""
            QPushButton {
                background-color: #2a6ea6;
                color: white;
                border-radius: 4px;
                padding: 8px 16px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #3a7eb6;
            }
        """)
        export_btn.clicked.connect(self.export_to_excel)
        footer_layout.addStretch()
        footer_layout.addWidget(export_btn)

        main_layout.addWidget(footer)

    def _init_summary_tab(self):
        layout = QVBoxLayout(self.summary_tab)

        # Key Metrics Section
        metrics_section = QGroupBox("Key Performance Indicators")
        metrics_section.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                font-size: 14px;
                border: 1px solid #cccccc;
                border-radius: 6px;
                margin-top: 12px;
                padding-top: 12px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """)

        metrics_layout = QHBoxLayout(metrics_section)

        # KPI cards with enhanced styling
        cards = [
            ("Total Pieces", f"{self.total_pieces}", "box-icon.png", "#4caf50"),
            ("Completed Pieces", f"{self.completed_pieces}", "check-icon.png", "#2196f3"),
            ("Throughput", f"{self.overall_throughput:.2f} pcs/h", "speed-icon.png", "#ff9800"),
            ("Cycle Time", f"{self.avg_cycle_time:.2f} s", "time-icon.png", "#9c27b0"),
            ("Profit", f"€{self.profit:.2f}", "money-icon.png", "#e91e63")
        ]

        for title, value, icon, color in cards:
            metrics_layout.addWidget(self._create_enhanced_card(title, value, color))

        layout.addWidget(metrics_section)

        # Charts Section - using matplotlib
        charts_section = QGroupBox("Visual Analytics")
        charts_section.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                font-size: 14px;
                border: 1px solid #cccccc;
                border-radius: 6px;
                margin-top: 12px;
                padding-top: 12px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """)

        charts_layout = QHBoxLayout(charts_section)

        # Utilization Chart
        utilization_chart = self._create_utilization_chart()
        charts_layout.addWidget(utilization_chart)

        layout.addWidget(charts_section)

    def _init_node_tab(self):
        layout = QVBoxLayout(self.node_tab)

        # Node statistics table with enhanced styling
        table_section = QGroupBox("Process Station Analysis")
        table_section.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                font-size: 14px;
                border: 1px solid #cccccc;
                border-radius: 6px;
                margin-top: 12px;
                padding-top: 12px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """)

        table_layout = QVBoxLayout(table_section)

        # Search and filter controls
        filter_layout = QHBoxLayout()
        search_label = QLabel("Filter stations:")
        search_label.setStyleSheet("font-weight: bold;")
        search_input = QLineEdit()
        search_input.setPlaceholderText("Type to filter...")
        search_input.setStyleSheet("""
            QLineEdit {
                border: 1px solid #cccccc;
                border-radius: 4px;
                padding: 5px;
            }
        """)
        filter_layout.addWidget(search_label)
        filter_layout.addWidget(search_input)
        filter_layout.addStretch()

        # Adicionar depois do search_input
        export_csv_btn = QPushButton("Export to CSV")
        export_csv_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border-radius: 4px;
                padding: 5px 10px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
        """)
        export_csv_btn.clicked.connect(self.export_to_csv)
        filter_layout.addWidget(export_csv_btn)

        table_layout.addLayout(filter_layout)

        # Enhanced table with styling
        table = QTableWidget()
        headers = [
            "Station", "Avg Time (s)", "Min Time (s)", "Max Time (s)",
            "Throughput (pcs/h)", "Utilization (%)"
        ]
        table.setColumnCount(len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.setRowCount(len(self.node_stats))

        # Interactive resizing
        hdr = table.horizontalHeader()
        hdr.setSectionResizeMode(QHeaderView.Interactive)
        hdr.setStretchLastSection(True)

        for r, (node, st) in enumerate(self.node_stats.items()):
            # Add utilization-based color coding
            utilization = st['utilization']
            color = "#ffffff"  # default white

            if utilization > 90:
                color = "#ffcdd2"  # red for high utilization
            elif utilization > 70:
                color = "#fff9c4"  # yellow for medium utilization
            elif utilization > 30:
                color = "#c8e6c9"  # green for good utilization

            for c, value in enumerate([
                node,
                f"{st['avg']:.2f}",
                f"{st['min']:.2f}",
                f"{st['max']:.2f}",
                f"{st['throughput']:.2f}",
                f"{st['utilization']:.1f}%"
            ]):
                item = QTableWidgetItem(value)
                item.setBackground(QColor(color))
                table.setItem(r, c, item)

        table_layout.addWidget(table)

        # Connect search filter functionality
        def filter_table():
            search_text = search_input.text().lower()
            for row in range(table.rowCount()):
                node_name = table.item(row, 0).text().lower()
                table.setRowHidden(row, search_text not in node_name)

        search_input.textChanged.connect(filter_table)

        layout.addWidget(table_section)

        # Bottleneck analysis section
        bottleneck_section = QGroupBox("Bottleneck Analysis")
        bottleneck_section.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                font-size: 14px;
                border: 1px solid #cccccc;
                border-radius: 6px;
                margin-top: 12px;
                padding-top: 12px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """)

        # Add bottleneck chart
        bottleneck_layout = QVBoxLayout(bottleneck_section)
        bottleneck_chart = self._create_bottleneck_chart()
        bottleneck_layout.addWidget(bottleneck_chart)

        # layout.addWidget(bottleneck_section)

    def _init_financial_tab(self):
        layout = QVBoxLayout(self.financial_tab)

        # Financial overview section
        financial_section = QGroupBox("Financial Overview")
        financial_section.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                font-size: 14px;
                border: 1px solid #cccccc;
                border-radius: 6px;
                margin-top: 12px;
                padding-top: 12px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """)

        financial_layout = QHBoxLayout(financial_section)

        # Financial cards with enhanced styling
        cards = [
            ("Revenue", f"€{self.revenue:.2f}", "#4caf50"),
            ("Operator Costs", f"€{self.total_operator_cost:.2f}", "#f44336"),
            ("Implementation", f"€{self.implementation_cost:.2f}", "#ff9800"),
            ("Profit", f"€{self.profit:.2f}", "#2196f3")
        ]

        for title, value, color in cards:
            financial_layout.addWidget(self._create_enhanced_card(title, value, color))

        layout.addWidget(financial_section)

        # Financial charts section
        chart_section = QGroupBox("Financial Analysis")
        chart_section.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                font-size: 14px;
                border: 1px solid #cccccc;
                border-radius: 6px;
                margin-top: 12px;
                padding-top: 12px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """)

        chart_layout = QHBoxLayout(chart_section)

        # Cost breakdown chart
        cost_chart = self._create_cost_breakdown_chart()
        chart_layout.addWidget(cost_chart)

        # Profit margin chart
        profit_chart = self._create_profit_chart()
        chart_layout.addWidget(profit_chart)

        layout.addWidget(chart_section)

        # ROI calculator
        roi_section = QGroupBox("Return on Investment Calculator")
        roi_section.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                font-size: 14px;
                border: 1px solid #cccccc;
                border-radius: 6px;
                margin-top: 12px;
                padding-top: 12px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """)

        roi_layout = QVBoxLayout(roi_section)

        # Time to ROI calculation
        if self.implementation_cost > 0 and self.profit > 0:
            days_to_roi = self.implementation_cost / (self.profit / (self.sim_time_h / 24))
            roi_text = f"Estimated time to recover investment: {days_to_roi:.1f} days"
        else:
            roi_text = "Cannot calculate ROI with current values"

        roi_label = QLabel(roi_text)
        roi_label.setStyleSheet("""
            font-size: 16px; 
            color: #2a6ea6;
            padding: 10px;
            background-color: #e7f0fa;
            border-radius: 4px;
        """)
        roi_label.setAlignment(Qt.AlignCenter)
        roi_layout.addWidget(roi_label)

        layout.addWidget(roi_section)

    def _create_enhanced_card(self, title, value, color):
        frame = QFrame()
        frame.setFrameShape(QFrame.StyledPanel)
        frame.setStyleSheet(f"""
            QFrame {{
                border: none;
                border-radius: 8px;
                background-color: white;
                box-shadow: 0 2px 5px rgba(0, 0, 0, 0.1);
            }}
        """)

        layout = QVBoxLayout(frame)

        # Color bar at top
        color_bar = QFrame()
        color_bar.setFixedHeight(5)
        color_bar.setStyleSheet(f"background-color: {color}; border: none; border-radius: 2px;")
        layout.addWidget(color_bar)

        # Title
        title_label = QLabel(title)
        title_label.setStyleSheet("font-size: 14px; color: #666666; font-weight: bold;")
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)

        # Value
        value_label = QLabel(value)
        value_label.setStyleSheet("font-size: 22px; font-weight: bold; color: #333333;")
        value_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(value_label)

        layout.setContentsMargins(15, 15, 15, 15)

        return frame

    def _create_utilization_chart(self):
        from matplotlib.figure import Figure
        from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas

        fig = Figure(figsize=(5, 4))
        canvas = FigureCanvas(fig)
        ax = fig.add_subplot(111)

        # Sort nodes by utilization for better visualization
        sorted_nodes = sorted(
            self.node_stats.items(),
            key=lambda x: x[1]['utilization'],
            reverse=True
        )

        nodes = [n[0] for n in sorted_nodes[:10]]  # Top 10 nodes
        utilization = [n[1]['utilization'] for n in sorted_nodes[:10]]

        colors = ['#2196f3' if u < 70 else '#ff9800' if u < 90 else '#f44336' for u in utilization]

        ax.barh(nodes, utilization, color=colors)
        ax.set_title('Station Utilization (%)')
        ax.set_xlabel('Utilization %')
        ax.grid(axis='x', linestyle='--', alpha=0.7)

        fig.tight_layout()
        return canvas

    def _create_throughput_chart(self):
        from matplotlib.figure import Figure
        from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas

        fig = Figure(figsize=(5, 4))
        canvas = FigureCanvas(fig)
        ax = fig.add_subplot(111)

        # Sort nodes by throughput
        sorted_nodes = sorted(
            self.node_stats.items(),
            key=lambda x: x[1]['throughput'],
            reverse=True
        )

        nodes = [n[0] for n in sorted_nodes[:10]]  # Top 10 nodes
        throughput = [n[1]['throughput'] for n in sorted_nodes[:10]]

        ax.bar(nodes, throughput, color='#2196f3')
        ax.set_title('Station Throughput (pcs/h)')
        ax.set_ylabel('Pieces per hour')
        ax.tick_params(axis='x', rotation=45)
        ax.grid(axis='y', linestyle='--', alpha=0.7)

        fig.tight_layout()
        return canvas

    def _create_bottleneck_chart(self):
        from matplotlib.figure import Figure
        from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas

        fig = Figure(figsize=(10, 4))
        canvas = FigureCanvas(fig)
        ax = fig.add_subplot(111)

        # Sort nodes by average time
        sorted_nodes = sorted(
            self.node_stats.items(),
            key=lambda x: x[1]['avg'],
            reverse=True
        )

        nodes = [n[0] for n in sorted_nodes[:8]]  # Top 8 bottlenecks
        avg_times = [n[1]['avg'] for n in sorted_nodes[:8]]

        # Calculate bottleneck impact percentage
        total_time = sum(avg_times)
        percentages = [t / total_time * 100 for t in avg_times]

        # Highlight the primary bottleneck
        colors = ['#f44336' if i == 0 else '#ff9800' if i == 1 else '#2196f3' for i in range(len(nodes))]

        bars = ax.bar(nodes, avg_times, color=colors)

        # Add percentage labels
        for i, p in enumerate(percentages):
            ax.annotate(f'{p:.1f}%',
                        xy=(i, avg_times[i]),
                        xytext=(0, 3),
                        textcoords="offset points",
                        ha='center', va='bottom')

        ax.set_title('Bottleneck Analysis - Process Time Impact')
        ax.set_ylabel('Average Process Time (s)')
        ax.tick_params(axis='x', rotation=45)
        ax.grid(axis='y', linestyle='--', alpha=0.7)

        fig.tight_layout()
        return canvas

    def _create_cost_breakdown_chart(self):
        from matplotlib.figure import Figure
        from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas

        fig = Figure(figsize=(5, 4))
        canvas = FigureCanvas(fig)
        ax = fig.add_subplot(111)

        labels = ['Operator Costs', 'Implementation']
        sizes = [self.total_operator_cost, self.implementation_cost]

        # Remove zero values
        filtered_labels = [label for label, size in zip(labels, sizes) if size > 0]
        filtered_sizes = [size for size in sizes if size > 0]

        if not filtered_sizes:
            ax.text(0.5, 0.5, 'No cost data available',
                    horizontalalignment='center', verticalalignment='center')
        else:
            ax.pie(filtered_sizes, labels=filtered_labels, autopct='%1.1f%%',
                   startangle=90, colors=['#ff9800', '#2196f3'])

        ax.set_title('Cost Breakdown')
        ax.axis('equal')

        fig.tight_layout()
        return canvas

    def _create_profit_chart(self):
        from matplotlib.figure import Figure
        from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas

        fig = Figure(figsize=(5, 4))
        canvas = FigureCanvas(fig)
        ax = fig.add_subplot(111)

        categories = ['Revenue', 'Total Cost', 'Profit']
        values = [self.revenue, self.total_operator_cost + self.implementation_cost, self.profit]
        colors = ['#4caf50', '#f44336', '#2196f3']

        ax.bar(categories, values, color=colors)
        ax.set_title('Financial Results')
        ax.set_ylabel('Amount (€)')
        ax.grid(axis='y', linestyle='--', alpha=0.7)

        # Add value labels
        for i, v in enumerate(values):
            ax.text(i, v + 0.1, f'€{v:.2f}', ha='center')

        fig.tight_layout()
        return canvas

    def export_to_excel(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Export Analysis to Excel", "", "Excel Files (*.xlsx)"
        )
        if not path:
            return

        # Create workbook with multiple sheets
        wb = openpyxl.Workbook()

        # Summary sheet
        summary_sheet = wb.active
        summary_sheet.title = "Summary"
        summary_sheet.append(["Simulation Summary"])
        summary_sheet.append(["Simulation Time (hours)", f"{self.sim_time_h:.2f}"])
        summary_sheet.append(["Total Pieces", self.total_pieces])
        summary_sheet.append(["Completed Pieces", self.completed_pieces])
        summary_sheet.append(["Overall Throughput (pcs/h)", f"{self.overall_throughput:.2f}"])
        summary_sheet.append(["Average Cycle Time (s)", f"{self.avg_cycle_time:.2f}"])
        summary_sheet.append([])
        summary_sheet.append(["Financial Results"])
        summary_sheet.append(["Revenue (€)", f"{self.revenue:.2f}"])
        summary_sheet.append(["Operator Costs (€)", f"{self.total_operator_cost:.2f}"])
        summary_sheet.append(["Implementation Cost (€)", f"{self.implementation_cost:.2f}"])
        summary_sheet.append(["Profit (€)", f"{self.profit:.2f}"])

        # Node performance sheet
        node_sheet = wb.create_sheet("Process Stations")
        node_sheet.append(["Node", "Avg Time (s)", "Min Time (s)", "Max Time (s)",
                           "Throughput (pcs/h)", "Utilization (%)"])

        for node, stats in self.node_stats.items():
            node_sheet.append([
                node,
                f"{stats['avg']:.2f}",
                f"{stats['min']:.2f}",
                f"{stats['max']:.2f}",
                f"{stats['throughput']:.2f}",
                f"{stats['utilization']:.2f}"
            ])

        wb.save(path)
        QMessageBox.information(self, "Export Complete", f"Analysis exported to {path}")


# ----------------------------------------------------------------------------
# ProcessEfficacyDialog: Cycle times of nodes
# ---------------------------------------------------------------------------
class ProcessEfficacyDialog(QDialog):
    """
    QDialog to analyze piece logs and report per-node timing metrics.
    Usage:
        dlg = ProcessEfficacyDialog(filename, parent)
        dlg.show()
    """
    def __init__(self, filename, parent=None):
        super().__init__(parent)
        self.filename = filename
        self.setWindowTitle("Process Efficacy Analysis")
        self.resize(800, 600)

        # Load and process data
        self.load_data()
        self.compute_stats()

        # Build the UI
        self.init_ui()

    def export_to_excel(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Export Process Efficacy to Excel", "", "Excel Files (*.xlsx)"
        )
        if not path:
            return

        # Ensure file has .xlsx extension
        if not path.endswith('.xlsx'):
            path += '.xlsx'

        # Create workbook with formatting
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Process Efficacy"

        # Add header row with styling
        header_font = openpyxl.styles.Font(bold=True, size=12, color="FFFFFF")
        header_fill = openpyxl.styles.PatternFill(start_color="2a6ea6", end_color="2a6ea6", fill_type="solid")

        # Get headers from table
        headers = []
        for column in range(self.table.columnCount()):
            headers.append(self.table.horizontalHeaderItem(column).text())

        # Write and style headers
        for col_idx, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col_idx, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = openpyxl.styles.Alignment(horizontal='center')

        # Write table data
        for row in range(self.table.rowCount()):
            for col in range(self.table.columnCount()):
                item = self.table.item(row, col)
                value = item.text() if item else ""
                cell = ws.cell(row=row + 2, column=col + 1, value=value)

                # Apply color formatting based on utilization (if applicable)
                if "Utilization" in headers[col] and item:
                    try:
                        util_value = float(value.strip('%'))
                        if util_value > 90:
                            cell.fill = openpyxl.styles.PatternFill(start_color="FFCCCC", end_color="FFCCCC",
                                                                    fill_type="solid")
                        elif util_value > 70:
                            cell.fill = openpyxl.styles.PatternFill(start_color="FFEEBA", end_color="FFEEBA",
                                                                    fill_type="solid")
                        elif util_value > 30:
                            cell.fill = openpyxl.styles.PatternFill(start_color="D4EDDA", end_color="D4EDDA",
                                                                    fill_type="solid")
                    except ValueError:
                        pass

        # Auto-adjust column widths
        for col in ws.columns:
            max_length = 0
            column = col[0].column_letter
            for cell in col:
                if cell.value:
                    max_length = max(max_length, len(str(cell.value)))
            adjusted_width = (max_length + 2) * 1.2
            ws.column_dimensions[column].width = adjusted_width

        wb.save(path)
        QMessageBox.information(self, "Export Complete", f"Process efficacy data exported to {path}")

    def load_data(self):
        """
        Reads the CSV and prepares piece IDs and DataFrame.
        """
        # Read CSV into DataFrame
        self.df = pd.read_csv(self.filename)
        # Ensure CYCLE_TIME is numeric
        self.df['CYCLE_TIME'] = pd.to_numeric(self.df['CYCLE_TIME'], errors='coerce')

        # Extract and sort unique piece IDs
        self.piece_ids = sorted(self.df['ID'].unique())

    def compute_stats(self):
        """
        Computes per-node action durations and aggregates.
        Excludes nodes with zero total duration.
        """
        # Extract node list from the first piece (sorted by CYCLE_TIME), preserving flow order
        first_piece = (
            self.df[self.df['ID'] == self.piece_ids[0]]
            .sort_values('CYCLE_TIME')
        )
        self.nodes = list(pd.unique(first_piece['NODE']))

        # Define start/end action pairs
        actions = [
            ('Manual Work Start', 'Manual Work End'),
            ('Automatic Work Start', 'Automatic Work End'),
            ('Loading Start', 'Loading End')
        ]

        # Initialize storage for durations
        self.stats = {node: {} for node in self.nodes}
        total_time = 0.0

        # Iterate each piece and each node
        for pid in self.piece_ids:
            # Sort rows within piece by ascending cycle time
            piece_df = (
                self.df[self.df['ID'] == pid]
                .sort_values('CYCLE_TIME')
            )

            for node in self.nodes:
                node_df = piece_df[piece_df['NODE'] == node]

                for start_label, end_label in actions:
                    # Find first occurrences of start and end
                    starts = node_df[node_df['COMMENT'] == start_label]
                    ends = node_df[node_df['COMMENT'] == end_label]

                    if not starts.empty and not ends.empty:
                        start_ct = starts['CYCLE_TIME'].iloc[0]
                        end_ct = ends['CYCLE_TIME'].iloc[0]
                        duration = end_ct - start_ct
                        key = start_label.split()[0].lower()  # 'manual', 'automatic', or 'loading'

                        # Append duration
                        self.stats[node].setdefault(key, []).append(duration)
                        total_time += duration

        # Aggregate results into a summary list for display
        self.summary = []
        for node, actions_dict in self.stats.items():
            # Calculate total duration for this node
            node_sum = sum(sum(vals) for vals in actions_dict.values())
            if node_sum <= 0:
                # Skip nodes with zero impact
                continue

            # Compute averages only if durations exist
            avg_manual = (
                sum(actions_dict.get('manual', [])) / len(actions_dict.get('manual', []))
            ) if actions_dict.get('manual') else 0.0
            avg_auto = (
                sum(actions_dict.get('automatic', [])) / len(actions_dict.get('automatic', []))
            ) if actions_dict.get('automatic') else 0.0
            avg_loading = (
                sum(actions_dict.get('loading', [])) / len(actions_dict.get('loading', []))
            ) if actions_dict.get('loading') else 0.0
            pct_total = (node_sum / total_time * 100) if total_time else 0.0

            self.summary.append({
                'node': node,
                'avg_manual': avg_manual,
                'avg_auto': avg_auto,
                'avg_loading': avg_loading,
                'percent_of_total': pct_total
            })

    def init_ui(self):
        """
        Builds the dialog UI: a spreadsheet-like table of per-node timing metrics.
        Columns can be resized interactively.
        """
        layout = QVBoxLayout(self)

        # Create and configure table widget
        table = QTableWidget(self)
        headers = ['Node', 'Avg Manual', 'Avg Automatic', 'Avg Loading', '% of Total Time']
        table.setColumnCount(len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.setRowCount(len(self.summary))

        # Allow interactive column resizing for a spreadsheet feel
        header = table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Interactive)
        header.setStretchLastSection(True)

        # Populate rows with formatted data
        for row_idx, row_data in enumerate(self.summary):
            table.setItem(row_idx, 0, QTableWidgetItem(str(row_data['node'])))
            table.setItem(row_idx, 1, QTableWidgetItem(f"{row_data['avg_manual']:.2f}"))
            table.setItem(row_idx, 2, QTableWidgetItem(f"{row_data['avg_auto']:.2f}"))
            table.setItem(row_idx, 3, QTableWidgetItem(f"{row_data['avg_loading']:.2f}"))
            table.setItem(row_idx, 4, QTableWidgetItem(f"{row_data['percent_of_total']:.1f}%"))

        layout.addWidget(table)

        # Adicione junto aos outros botões da interface
        self.table = table
        # Adicione junto aos outros botões da interface
        export_excel_btn = QPushButton("Export to Excel")
        export_excel_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border-radius: 4px;
                padding: 5px 10px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
        """)
        export_excel_btn.clicked.connect(self.export_to_excel)
        layout.addWidget(export_excel_btn)  # Adicione ao layout existente

