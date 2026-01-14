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
from logic import *
from gui_elements import *
from dialogs import *


# ----------------------------------------------------------------------------
# MainWindow: Contains top menu, left panel (elements),
# and central GraphicsView (canvas).
# ----------------------------------------------------------------------------
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Simulation Framework")
        self.resize(1920, 1080)

        QApplication.instance().setAttribute(Qt.AA_EnableHighDpiScaling)
        QApplication.instance().setAttribute(Qt.AA_UseHighDpiPixmaps)

        # Logic
        self.env = create_env()
        self.nodes = []

        # Creates top menu bar
        menubar = QMenuBar()
        file_menu = menubar.addMenu("File")
        edit_menu = menubar.addMenu("Edit")
        view_menu = menubar.addMenu("View")
        settings_menu = menubar.addMenu("Settings")

        self.save_action = QAction("Save File", self)
        self.save_action.triggered.connect(self.save_file)
        self.save_new_action = QAction("Save New", self)
        self.save_new_action.triggered.connect(self.save_new_file)
        self.load_action = QAction("Load File", self)
        self.load_action.triggered.connect(self.load_file)
        self.new_action = QAction("New File", self)
        self.new_action.triggered.connect(self.new_file)

        file_menu.addAction(self.save_action)
        file_menu.addAction(self.save_new_action)
        file_menu.addAction(self.load_action)
        file_menu.addAction(self.new_action)

        # Adds the run simulation button
        self.play_button = QAction(QIcon("assets/icons/play.png"), "Run Simulation", self)
        self.play_button.setToolTip("Run Simulation")
        self.play_button.triggered.connect(self.run_simulation)
        menubar.addAction(self.play_button)

        # Adds the validate system button
        self.validate_button = QAction(QIcon("assets/icons/check.png"), "Validate System", self)
        self.validate_button.setToolTip("Check if the system is valid")
        self.validate_button.triggered.connect(self.validate_system)
        menubar.addAction(self.validate_button)

        # Adds the save file button
        self.save_file_button = QAction(QIcon("assets/icons/save.png"), "Save File", self)
        self.save_file_button.setToolTip("Save the current file")
        self.save_file_button.triggered.connect(self.save_file)
        menubar.addAction(self.save_file_button)

        self.setMenuBar(menubar)

        # Multi-canvas: QTabWidget
        self.tab_widget = QTabWidget()
        self.tab_widget.setTabsClosable(True)
        self.tab_widget.tabCloseRequested.connect(self.close_tab)
        self.tab_widget.currentChanged.connect(self.update_window_ti)

        # Add first tab by default
        self.add_new_canvas_tab()

        self.tab_widget.tabBar().addTab(QIcon("assets/icons/plus.png"), "")
        self.tab_widget.tabBar().setTabButton(self.tab_widget.tabBar().count() - 1, QTabBar.RightSide, None)
        self.tab_widget.tabBarClicked.connect(self.handle_tab_click)

        # Wrap the view in a layout for consistent margins
        central_layout = QVBoxLayout()
        central_layout.addWidget(self.tab_widget)
        central_widget = QWidget()
        central_widget.setLayout(central_layout)
        self.setCentralWidget(central_widget)

        # Create custom styled dock for Elements
        left_dock = QDockWidget("Elements", self)
        left_layout = QVBoxLayout()
        left_layout.setContentsMargins(0, 0, 0, 0)

        # Create a container widget with header styling
        elements_container = QWidget()
        elements_layout = QVBoxLayout(elements_container)
        elements_layout.setContentsMargins(8, 8, 8, 8)

        # Create header
        header_layout = QHBoxLayout()
        header_layout.addStretch()
        elements_layout.addLayout(header_layout)

        # Creates the element tree
        self.element_tree = QTreeWidget()
        self.element_tree.setHeaderHidden(True)
        # Enables double click to spawn elements
        self.element_tree.itemDoubleClicked.connect(self.element_spawn)
        # Enables right click to show context menu
        self.element_tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self.element_tree.customContextMenuRequested.connect(self.element_menu)

        # Enables button to add elements
        add_btn = QPushButton("Add Element")
        add_btn.clicked.connect(self.element_add)

        # Create search bar
        search_bar = QLineEdit()
        search_bar.setPlaceholderText("Search")
        search_bar.setFixedHeight(add_btn.sizeHint().height())
        search_bar.setStyleSheet(add_btn.styleSheet())  # Match style if custom
        search_icon = QIcon("assets/icons/magnifier.png")  # Use your magnifier icon path
        search_action = QAction(search_icon, "", search_bar)
        search_bar.addAction(search_action, QLineEdit.LeadingPosition)

        # Store for later use
        self.search_bar = search_bar

        # Connect search
        search_bar.textChanged.connect(self.filter_element_tree)

        # Add elements to the container
        elements_layout.addWidget(add_btn)
        elements_layout.addWidget(search_bar)
        elements_layout.addWidget(self.element_tree)

        # Set the layout directly to the container
        elements_container.setLayout(elements_layout)
        left_dock.setWidget(elements_container)
        left_dock.setAllowedAreas(Qt.LeftDockWidgetArea)
        self.addDockWidget(Qt.LeftDockWidgetArea, left_dock)

        # Load elements from JSON file
        self.load_elements()

        # Creates file logic
        self.update_window_ti()

    def handle_tab_click(self, index):
        if index == self.tab_widget.count() - 1:
            self.add_new_canvas_tab()
            self.tab_widget.setCurrentIndex(0)

    def add_new_canvas_tab(self, file_path=None, data=None):
        scene = GraphicsScene()
        view = GraphicsView(scene)
        view.startTimer(16)
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(view)
        tab.setLayout(layout)
        tab.scene = scene
        tab.view = view
        tab.file_path = file_path
        tab.is_dirty = False

        if data:
            self._deserialize_scene(data, scene)

        file_name = os.path.basename(file_path) if file_path else "Untitled.sim"
        self.tab_widget.insertTab(0, tab, file_name)
        self.tab_widget.setCurrentIndex(0)

    def handle_tab_changed(self, index):
        if index == self.tab_widget.count() - 1:
            self.add_new_canvas_tab()

    def close_tab(self, index):

        tab = self.tab_widget.widget(index)
        if getattr(tab, "scene", None) and tab.scene.is_dirty:
            reply = QMessageBox.question(self, "Unsaved Changes",
                                         "You have unsaved changes. Save before closing?",
                                         QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel)
            if reply == QMessageBox.Save:
                self.save_file()
            elif reply == QMessageBox.Cancel:
                return
        self.tab_widget.removeTab(index)

    def current_tab(self):
        return self.tab_widget.currentWidget()

    def current_scene(self):
        tab = self.current_tab()
        return getattr(tab, "scene", None)

    def current_view(self):
        tab = self.current_tab()
        return getattr(tab, "view", None)

    def filter_element_tree(self, text):
        # Normalize search string
        search = text.lower().replace(" ", "")
        for i in range(self.element_tree.topLevelItemCount()):
            class_item = self.element_tree.topLevelItem(i)
            class_title = class_item.text(0).lower().replace(" ", "")
            class_match = search in class_title
            any_child_visible = False
            for j in range(class_item.childCount()):
                child = class_item.child(j)
                element_name = child.text(0).lower().replace(" ", "")
                match = search in element_name or class_match
                child.setHidden(not match)
                if match:
                    any_child_visible = True
            class_item.setHidden(not (class_match or any_child_visible))

    def update_window_ti(self):
        tab = self.current_tab()

        if tab and getattr(tab, "file_path", None):
            file_name = os.path.basename(tab.file_path)
        else:
            file_name = "Untitled.sim"
        if tab and getattr(tab, "scene", None) and tab.scene.is_dirty:
            file_name += " *"
        self.setWindowTitle(file_name)
        # Update tab text as well
        idx = self.tab_widget.currentIndex()
        if idx >= 0:
            if self.tab_widget.tabText(idx).strip() != "":
                self.tab_widget.setTabText(idx, file_name)

    def save_file(self):
        tab = self.current_tab()
        if not tab.file_path:
            return self.save_new_file()
        self._save_to_path(tab.file_path, tab.scene)
        tab.scene.is_dirty = False
        self.update_window_ti()

    def _save_to_path(self, path, scene):
        data = self._serialize_scene(scene)
        with open(path, "w") as f:
            json.dump(data, f, indent=4)

    def _serialize_scene(self, scene):

        # Saves node information
        nodes = []
        for n in scene.nodes:
            nodes.append(
                {
                    "type": n.__class__.__name__,
                    "id": n.node_id,
                    "file_name": n.file_name,
                    "pos": [n.pos().x(), n.pos().y()],
                }
            )

        # Saves connections
        connections = []
        for c in scene.connections:
            connections.append(
                {
                    "source_id": c.source_node.node_id,
                    "target_id": c.target_node.node_id,
                    "source_conn_index": c.source_conn_index,
                    "target_conn_index": c.target_conn_index,
                    "is_operator": c.is_operator,
                    "input_quantity": c.input_quantity,
                }
            )

        # Saves scene information
        scene_info = {
            "current_id": scene.next_node_id,
        }

        return {
            "nodes": nodes,
            "connections": connections,
            "scene": scene_info,
        }

    def _deserialize_scene(self, data, scene):

        # Clears canvas
        scene.clear()
        scene.nodes.clear()
        scene.connections.clear()
        scene.next_node_id = data["scene"]["current_id"]

        # Recreates nodes
        for n in data["nodes"]:

            # Loads element data from JSON file
            element = None
            file_path = os.path.join("data", "elements", n["file_name"])
            if os.path.exists(file_path):
                with open(file_path, "r") as f:
                    element = json.load(f)

            if not element:
                continue

            # Creates node
            if n["type"] == "OperatorElement":
                node = OperatorElement(scene, element["name"], element["image_filename"], n["file_name"],
                                       n["id"])
            else:
                node = ElementSquare(scene, element["io"], element["name"], element["image_filename"],
                                     element["element_class"], n["file_name"], n["id"])

            node.setPos(QPointF(n["pos"][0], n["pos"][1]))
            scene.addItem(node)
            scene.nodes.append(node)

        # Recreates connections
        for c in data["connections"]:
            src = self._get_scene_node_by_id(c["source_id"], scene)
            tgt = self._get_scene_node_by_id(c["target_id"], scene)

            if not src or not tgt:
                continue

            if c["is_operator"]:
                line_item = DoubleArrowLineItem()
                scene.addItem(line_item)
                conn = ConnectionLine(src, src.node_id, 0, line_item)
                conn.is_operator = True
                conn.set_target(tgt, tgt.node_id, 0)

            else:
                line_item = ArrowLineItem()
                scene.addItem(line_item)
                conn = ConnectionLine(src, src.node_id, c["source_conn_index"], line_item)
                conn.set_target(tgt, tgt.node_id, c["target_conn_index"])
                conn.input_quantity = c["input_quantity"]

                if (conn.target_node and hasattr(conn.target_node, 'element_class') and
                        conn.target_node.element_class == "Process" and not conn.is_operator):
                    # Set the input quantity text for Process inputs
                    connector = conn.target_node.input_connectors[conn.target_conn_index]
                    connector.text_item.setPlainText(str(conn.input_quantity))
                    connector.text_item.setVisible(True)

            scene.connections.append(conn)
            conn.update_line()
            line_item.setZValue(1)

    def ask_save_if_dirty(self, scene):
        if scene.is_dirty:
            reply = QMessageBox.question(self, "Unsaved Changes",
                                         "You have unsaved changes. Do you want to save them?",
                                         QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel)

            if reply == QMessageBox.Save:
                self.save_file()
                return True
            elif reply == QMessageBox.Cancel:
                return False
        return True

    def new_file(self):
        self.add_new_canvas_tab()

    def load_file(self):
        tab = self.current_tab()
        # Only allow loading a new file if the current tab is empty or has no file path
        if self.tab_widget.count() == 2 and tab.file_path is None:
            self.tab_widget.removeTab(self.tab_widget.currentIndex())

        path, _ = QFileDialog.getOpenFileName(self, "Load File", "", "Simulation Files (*.sim)")
        if path:
            with open(path, "r") as f:
                data = json.load(f)
                self.add_new_canvas_tab(file_path=path, data=data)

    def save_new_file(self):
        tab = self.current_tab()
        path, _ = QFileDialog.getSaveFileName(self, "Save File", "", "Simulation Files (*.sim)")
        if path:
            tab.file_path = path
            self._save_to_path(path, tab.scene)
            tab.scene.is_dirty = False
            self.update_window_ti()

        return path

    def _get_scene_node_by_id(self, node_id, scene):
        for node in scene.nodes:
            if node.node_id == node_id:
                return node
        return None

    def load_elements(self):
        # Clear the current list of elements
        self.elements = []
        self.element_tree.clear()

        # Path to the elements folder
        element_folder = os.path.join("data", "elements")

        # Create the folder if it doesn't exist
        if not os.path.exists(element_folder):
            os.makedirs(element_folder)

        # Load all JSON files in the elements folder
        for element in os.listdir(element_folder):
            if element.lower().endswith(".json"):
                path = os.path.join(element_folder, element)
                with open(path, "r") as f:
                    data = json.load(f)
                    data["filename"] = element
                    self.elements.append(data)

        # Divides elements into the classes
        classes = {}
        for element in self.elements:
            cls = element["element_class"]
            if cls not in classes:
                classes[cls] = []
            classes[cls].append(element)

        # Create the tree widget
        for cls, elements in classes.items():
            class_item = QTreeWidgetItem(self.element_tree)
            class_item.setText(0, cls)
            for element in elements:
                child = QTreeWidgetItem(class_item)
                child.setText(0, element["name"])
                child.setData(0, Qt.UserRole, element)

        # Expand the tree
        self.element_tree.expandAll()

    def element_spawn(self, item, column):
        # When an element is double-clicked, create a new instance on the canvas
        if item.parent() is None:
            return
        element = item.data(0, Qt.UserRole)
        view = self.current_view()
        scene = self.current_scene()
        if not view or not scene:
            self.show_no_canvas_error()
            return
        pos = view.mapToScene(view.viewport().rect().center())
        scene.add_node(element["io"], element["image_filename"], pos, element["name"],
                       element["element_class"],
                       file_name=element["filename"])

    def element_menu(self, pos):
        # Context menu for elements: delete or edit properties
        item = self.element_tree.itemAt(pos)
        if item and item.parent():
            element = item.data(0, Qt.UserRole)
            menu = QMenu()
            delete_action = menu.addAction("Delete")
            properties_action = menu.addAction("Properties")
            action = menu.exec_(self.element_tree.viewport().mapToGlobal(pos))

            if action == delete_action:
                element_folder = os.path.join("data", "elements")
                path = os.path.join(element_folder, element["filename"])
                if os.path.exists(path):
                    os.remove(path)
                self.load_elements()
            elif action == properties_action:
                dialog = AddEditElementDialog(self, element_data=element)
                if dialog.exec_() == QDialog.Accepted:
                    new_element = dialog.get_element_data()
                    element_folder = os.path.join("data", "elements")
                    path = os.path.join(element_folder, element["filename"])
                    with open(path, "w") as f:
                        json.dump(new_element, f, indent=4)

                    # Updates scene elements
                    num_updated = self.update_scene_element(element["filename"], new_element)
                    if num_updated > 0:
                        QMessageBox.information(
                            self,
                            "Updated Element",
                            f"{num_updated} instance(s) of this element were updated on the canvas."
                        )

                    self.load_elements()

    def element_add(self):
        # Opens the dialog and creates/replaces the save file
        dialog = AddEditElementDialog(self)
        if dialog.exec_() == QDialog.Accepted:
            element = dialog.get_element_data()
            elements_folder = os.path.join("data", "elements")
            if not os.path.exists(elements_folder):
                os.makedirs(elements_folder)

            # Generate a unique filename based on timestamp
            filename = f"element_{int(time.time() * 1000)}.json"
            path = os.path.join(elements_folder, filename)

            with open(path, "w") as f:
                json.dump(element, f, indent=4)
            self.load_elements()

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Delete, Qt.Key_Backspace):
            scene = self.current_scene()
            for item in scene.selectedItems():
                if isinstance(item, (ElementSquare, OperatorElement)):
                    scene.delete_node(item)
                elif isinstance(item, (ArrowLineItem, DoubleArrowLineItem)):
                    # Find and remove the connection associated with this line item
                    for conn in scene.connections[:]:
                        if conn.line_item == item:
                            scene.delete_connection(conn)
                            scene.mark_dirty()
                            break
            event.accept()
        else:
            super().keyPressEvent(event)

    def _load_element_data(self, file_name):
        elements_dir = os.path.join("data", "elements")
        file_path = os.path.join(elements_dir, file_name)
        if os.path.exists(file_path):
            with open(file_path, "r") as f:
                return json.load(f)
        return None


    def _make_logic_node(self, file_name, node_id):
        data = self._load_element_data(file_name)
        if data:
            cls = data.get("element_class")
            if cls == "Source":
                return Source(
                    env=self.env,
                    name=data.get("name"),
                    capacity=data.get("capacity"),
                    node_id=node_id,
                )
            elif cls == "Process":
                return Process(
                    env=self.env,
                    capacity=1,
                    name=data.get("name"),
                    node_id=node_id,
                    mode=data.get("operation_mode", "automatic"),
                    inputs=int(data.get("io", "1|1").split("|")[0]),
                    outputs=int(data.get("io", "1|1").split("|")[1]),
                    operator_time=data.get("operator_time"),
                    error_rate=data.get("error_rate"),
                    loading_time_mu=data.get("loading_time_mu", 1),
                    loading_time_sigma=data.get("loading_time_sigma", 0),
                    process_time_mu=data.get("process_time_mu", 1),
                    process_time_sigma=data.get("process_time_sigma", 0),
                )
            elif cls == "Target":
                return Target(
                    env=self.env,
                    name=data.get("name"),
                    node_id=node_id,
                    loading_time_mu=data.get("loading_time_mu", 1),
                    loading_time_sigma=data.get("loading_time_sigma", 0),
                )
            elif cls == "Buffer":
                return Buffer(
                    env=self.env,
                    name=data.get("name"),
                    node_id=node_id,
                    capacity=data.get("capacity"),
                    loading_time_mu=data.get("loading_time_mu", 1),
                    loading_time_sigma=data.get("loading_time_sigma", 0),
                    inputs=int(data.get("io", "1|1").split("|")[0]),
                    outputs=int(data.get("io", "1|1").split("|")[1]),
                )
            elif cls == "Conveyor":
                return Conveyor(
                    env=self.env,
                    name=data.get("name"),
                    node_id=node_id,
                    capacity=data.get("capacity", 1),
                    loading_time_mu=data.get("loading_time_mu", 1),
                    loading_time_sigma=data.get("loading_time_sigma", 0),
                    process_time_mu=data.get("process_time_mu", 1),
                    process_time_sigma=data.get("process_time_sigma", 0),
                    inputs=int(data.get("io", "1|1").split("|")[0]),
                    outputs=int(data.get("io", "1|1").split("|")[1]),
                )
            elif cls == "Operator":
                return Operator(
                    env=self.env,
                    name=data.get("name"),
                    hourly_cost=data.get("hourly_operation_cost"),
                    fatigue_factor=data.get("fatigue_factor"),
                    skill_level= data.get("skill_level", 1),
                    node_id=node_id,
                )

    def run_simulation(self):

        # Creates the environment and nodes
        scene = self.current_scene()

        # Creates nodes and env
        self.env = create_env()
        self.create_nodes()

        # Validates the closed system
        validation_results = validate_closed_system(self.nodes)

        if not validation_results['is_valid']:
            self.show_fail_message(validation_results['error'])
            return

        # Show simulation parameters dialog
        dialog = SimulationPopup(self)
        if dialog.exec_() != QDialog.Accepted:
            return
        params = dialog.get_params()
        pieceLogFile, operatorLogFile, flows = run_simulation(
            env=self.env,
            nodes=self.nodes,
            numPeriods=1,
            timePerPeriod=params["totalSeconds"],
            numPieces=5000,
        )

        # log_popup = LogPopup(log_filename, self)
        # log_popup.show()

        pieceLog = SpreadsheetPopup(pieceLogFile, self)
        pieceLog.show()

        # operatorLog = SpreadsheetPopup(operatorLogFile, self)
        # peratorLog.show()

        # flow_popup = FlowPopup(flows[0], self)
        # flow_popup.show()

        cycletimeLog = ProcessEfficacyDialog(pieceLogFile,self)
        cycletimeLog.show()

        dashboardLog = KPIAnalysisDialog(
            filename=pieceLogFile,
            nodes=self.nodes,
            ppc=params['unitProfit'],
            implementation_cost=params['implementationCost'],
            simulation_time_sec=params["totalSeconds"],
            parent=self
        )

        dashboardLog.show()


    def validate_system(self):

        # Creates nodes and env
        self.env = create_env()
        self.create_nodes()

        validation_results = validate_closed_system(self.nodes)
        if validation_results['is_valid']:
            self.show_success_message()
        else:
            # Format errors as bullet points
            error = validation_results['error']
            if isinstance(error, list):
                error_text = "\n• " + "\n• ".join(str(e) for e in error)
            else:
                error_text = str(error)
            self.show_fail_message(error_text)

    def create_nodes(self):

        # Clear previous nodes and connections
        self.nodes.clear()

        # Create a mapping from scene nodes to logic nodes
        scene = self.current_scene()

        # Creates and appends new logic nodes
        for node in scene.nodes:
            logic_node = self._make_logic_node(node.file_name, node.node_id)
            self.nodes.append(logic_node)

        # Create logic connections
        for c in scene.connections:

            src = getNodeById(self.nodes, c.source_node_id)
            tgt = getNodeById(self.nodes, c.target_node_id)

            if c.is_operator:
                if hasattr(src, "set_operator_id"):
                    src.set_operator_id(tgt.id)
            else:

                if hasattr(src, "add_outputs"):
                    src.add_outputs(tgt)
                if hasattr(tgt, "add_inputs"):
                    tgt.add_inputs(src)

                if isinstance(tgt, Process):
                    tgt.set_input_quantity(src, c.input_quantity)

    def show_success_message(self):
        msg = QMessageBox(self)
        msg.setIcon(QMessageBox.Information)
        msg.setWindowTitle("Sucess")
        msg.setText("✅ VALID System: All nodes are correctly connected.")
        msg.setStyleSheet("QLabel{color: green; font-weight: bold;}")
        msg.setStandardButtons(QMessageBox.Ok)
        msg.exec_()

    def show_fail_message(self, error):
        msg = QMessageBox(self)
        msg.setIcon(QMessageBox.Warning)
        msg.setWindowTitle("Fail")
        msg.setText(f"❌ INVALID System: {error}")
        msg.setStyleSheet("QLabel{color: red; font-weight: bold;}")
        msg.setStandardButtons(QMessageBox.Ok)
        msg.exec_()

    def show_no_canvas_error(self):
        msg = QMessageBox(self)
        msg.setIcon(QMessageBox.Warning)
        msg.setWindowTitle("No Canvas")
        msg.setText("❌ No canvas available. Please create a new file or load an existing one first.")
        msg.setStyleSheet("QLabel{color: red; font-weight: bold;}")
        msg.setStandardButtons(QMessageBox.Ok)
        msg.exec_()

    def update_scene_element(self, filename, element_data):

        updated_count = 0
        scene = self.current_scene()
        for node in scene.nodes[:]:

            if node.file_name == filename:

                pos = node.pos()
                node_id = node.node_id

                connection_info = []
                for conn in scene.connections:
                    if conn.target_node == node and not conn.is_operator and hasattr(conn, 'input_quantity'):
                        connection_info.append({
                            'source_node_id': conn.source_node_id,
                            'target_conn_index': conn.target_conn_index,
                            'input_quantity': conn.input_quantity
                        })

                scene.removeItem(node)
                if node in scene.nodes:
                    scene.nodes.remove(node)

                if element_data["element_class"] == "Operator":
                    new_node = OperatorElement(
                        scene,
                        element_data["name"],
                        element_data["image_filename"],
                        filename,
                        node_id
                    )
                else:
                    new_node = ElementSquare(
                        scene,
                        element_data["io"],
                        element_data["name"],
                        element_data["image_filename"],
                        element_data["element_class"],
                        filename,
                        node_id
                    )

                new_node.setPos(pos)
                scene.addItem(new_node)
                scene.nodes.append(new_node)
                updated_count += 1

                for conn in scene.connections:
                    if conn.source_node_id == node_id:
                        conn.source_node = new_node
                        conn.update_line()
                    if conn.target_node_id == node_id:
                        conn.target_node = new_node
                        conn.update_line()

                        if not conn.is_operator and new_node.element_class == "Process":
                            for saved_conn in connection_info:
                                if (saved_conn['source_node_id'] == conn.source_node_id and
                                        saved_conn['target_conn_index'] == conn.target_conn_index):
                                    conn.input_quantity = saved_conn['input_quantity']
                                    new_node.input_connectors[conn.target_conn_index].text_item.setPlainText(
                                        str(saved_conn['input_quantity']))
                                    new_node.input_connectors[conn.target_conn_index].text_item.setVisible(True)
                                    break

        if updated_count > 0:
            scene.mark_dirty()
        return updated_count

    def show_kpi_analysis(self, piece_log_file):
        """Show KPI analysis for the given piece log file"""
        try:
            # Create nodes for the current scene
            self.env = create_env()
            self.create_nodes()

            # Open KPI analysis dialog
            kpi_dialog = KPIAnalysisDialog(piece_log_file, self.nodes, self)
            kpi_dialog.exec_()

        except Exception as e:
            QMessageBox.critical(self, "KPI Analysis Error", f"Failed to open KPI analysis:\n{str(e)}")

# ----------------------------------------------------------------------------
# GraphicsScene: The canvas where nodes and connections live
# ----------------------------------------------------------------------------
class GraphicsScene(QGraphicsScene):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setSceneRect(-10000, -10000, 20000, 20000)
        self.next_node_id = 0
        self.current_connection = None
        self.current_line_item = None
        self.nodes = []
        self.connections = []
        self.is_dirty = False

        # Grid settings
        self.fine_grid_size = 10
        self.fine_pen = QPen(QColor("#DDDEEE"), 0)

        self.major_grid_size = 100
        self.major_pen = QPen(QColor("#CCCCCC"), 0)
        self.axis_pen = QPen(QColor("#BBBBBB"), 0)

        self.label_font = QFont("Arial", 8)
        self.label_color = QColor("#333333")

    def drawForeground(self, painter: QPainter, rect: QRectF):
        painter.save()
        pen = QPen(QColor("red"), 10)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        scene_rect = self.sceneRect()
        scene_rect.adjust(0, 0, 30, 70)
        painter.drawRect(scene_rect)
        painter.restore()

    def drawBackground(self, painter: QPainter, rect: QRectF):
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.TextAntialiasing, True)

        # Compute the visible area, snapped to the fine grid
        left = math.floor(rect.left() / self.fine_grid_size) * self.fine_grid_size
        right = math.ceil(rect.right() / self.fine_grid_size) * self.fine_grid_size
        top = math.floor(rect.top() / self.fine_grid_size) * self.fine_grid_size
        bottom = math.ceil(rect.bottom() / self.fine_grid_size) * self.fine_grid_size

        # Draw fine grid lines every 1 unit
        x = left
        while x <= right:
            painter.setPen(self.fine_pen)
            painter.drawLine(QPointF(x, top), QPointF(x, bottom))
            x += self.fine_grid_size

        y = top
        while y <= bottom:
            painter.setPen(self.fine_pen)
            painter.drawLine(QPointF(left, y), QPointF(right, y))
            y += self.fine_grid_size

        # Draw major grid lines every 10 units (darker), with labels at axes
        x = math.floor(left / self.major_grid_size) * self.major_grid_size
        while x <= right:

            pen = self.axis_pen if x == 0 else self.major_pen
            painter.setPen(pen)
            painter.drawLine(QPointF(x, top), QPointF(x, bottom))

            if x % self.major_grid_size == 0:
                painter.setFont(self.label_font)
                painter.setPen(self.label_color)

            x += self.major_grid_size

        y = math.floor(top / self.major_grid_size) * self.major_grid_size
        while y <= bottom:
            pen = self.axis_pen if y == 0 else self.major_pen
            painter.setPen(pen)
            painter.drawLine(QPointF(left, y), QPointF(right, y))

            if y % self.major_grid_size == 0:
                painter.setFont(self.label_font)
                painter.setPen(self.label_color)

            y += self.major_grid_size

    def mark_dirty(self):
        self.is_dirty = True

        for view in self.views():
            window = view.window()
            if hasattr(window, "update_window_ti"):
                window.update_window_ti()

    def add_node(self, io_config, image_filename, pos, name=None, element_class=None, file_name=None):

        self.next_node_id += 1
        if io_config == "OP":
            node = OperatorElement(self, name, image_filename, file_name, self.next_node_id)
        else:
            node = ElementSquare(self, io_config, name, image_filename, element_class, file_name, self.next_node_id)

        node.setPos(pos)
        self.addItem(node)
        self.nodes.append(node)

        self.mark_dirty()

        return node

    def handle_connector_click(self, connector):

        # Handle operator connector clicks
        if hasattr(connector, 'is_operator') and connector.is_operator:

            # If we're starting a new connection from a Process's operator connector
            if self.current_connection is None and not isinstance(connector.parent_node, OperatorElement):

                # Only allow starting connections from Processs to operators
                line_item = DoubleArrowLineItem()
                self.addItem(line_item)
                c = ConnectionLine(connector.parent_node, connector.parent_node.node_id, connector.index, line_item)
                c.is_operator = True
                self.current_connection = c
                self.current_line_item = line_item

            # If we're completing a connection to an operator
            elif self.current_connection is not None and isinstance(connector.parent_node, OperatorElement):

                source_node = self.current_connection.source_node

                # Only allow connections from Processs to operators (not from operators)
                if isinstance(source_node, OperatorElement):
                    self.remove_in_progress_line()
                    return

                # Prevent connecting to self
                if source_node == connector.parent_node:
                    self.remove_in_progress_line()
                    return

                # Check if source (Process) already has an operator connection
                for conn in self.connections[:]:
                    if conn.is_operator and conn.source_node == source_node:
                        # Remove existing operator connection from this Process
                        self.delete_connection(conn)
                        break

                # Complete the connection
                self.current_connection.set_target(connector.parent_node, connector.parent_node.node_id,
                                                   connector.index)
                self.connections.append(self.current_connection)
                self.current_line_item.setZValue(1)
                self.current_connection = None
                self.current_line_item = None
                self.mark_dirty()

            # If trying to start from an operator or complete to a Process's operator, cancel
            else:
                self.remove_in_progress_line()
            return

        # Handle normal Process connectors (inputs/outputs)
        if connector.is_input:

            if self.current_connection is not None:
                if self.current_connection.source_node != connector.parent_node:
                    # Check for existing connection to this input
                    existing_input_connection = None
                    for conn in self.connections:
                        if not conn.is_operator and conn.target_node == connector.parent_node and conn.target_conn_index == connector.index:
                            existing_input_connection = conn
                            break

                    # If input already connected, ignore
                    if existing_input_connection:
                        self.remove_in_progress_line()
                        return

                    # Check for existing connection between these nodes
                    existing_connection = None
                    for conn in self.connections:
                        if not conn.is_operator and conn.source_node == self.current_connection.source_node and conn.target_node == connector.parent_node:
                            existing_connection = conn
                            break

                    # Set the target and add connection
                    self.current_connection.set_target(connector.parent_node, connector.parent_node.node_id,
                                                       connector.index)
                    self.connections.append(self.current_connection)
                    self.current_line_item.setZValue(1)

                    # Set input_quantity if the target is a Process Input
                    if connector.parent_node.element_class == "Process":
                        value, ok = QInputDialog.getInt(None, "Input Quantity",
                                                        "Set the input quantity of product for this Process input:", 1,
                                                        1, 100)
                        if ok:
                            self.current_connection.input_quantity = value
                            connector.parent_node.input_connectors[connector.index].text_item.setPlainText(str(value))
                            connector.parent_node.input_connectors[connector.index].text_item.setVisible(True)
                        else:
                            self.connections.remove(self.current_connection)

                    self.mark_dirty()

                else:
                    self.remove_in_progress_line()
                self.current_connection = None
                self.current_line_item = None
        else:
            # Check for existing connection to this output
            existing_input_connection = None
            for conn in self.connections:
                if conn.source_node == connector.parent_node and conn.source_conn_index == connector.index and not conn.is_operator:
                    existing_input_connection = conn
                    break

            # If output already connected, ignore
            if existing_input_connection:
                self.remove_in_progress_line()
                return

            # Starting a new connection from an output connector
            if self.current_connection is None:
                line_item = ArrowLineItem()
                self.addItem(line_item)
                c = ConnectionLine(connector.parent_node, connector.parent_node.node_id, connector.index, line_item)
                self.current_connection = c
                self.current_line_item = line_item

    def remove_in_progress_line(self):
        if self.current_line_item:
            self.removeItem(self.current_line_item)
        self.current_line_item = None
        self.current_connection = None

    def mousePressEvent(self, event):
        item = self.itemAt(event.scenePos(), QTransform())
        if self.current_connection is not None:
            if not isinstance(item, (IOConnectorSquare, OperatorConnectorSquare)):
                self.remove_in_progress_line()
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.current_connection and not self.current_connection.target_node:
            if self.current_line_item:
                src_pt = self.current_connection.source_connector_scene_pos()
                mouse_pt = event.scenePos()
                self.current_line_item.setLine(src_pt.x(), src_pt.y(), mouse_pt.x(), mouse_pt.y())
        super().mouseMoveEvent(event)

    def delete_node(self, node):
        connections_to_remove = [conn for conn in self.connections if
                                 conn.source_node == node or conn.target_node == node]
        for conn in connections_to_remove:
            self.delete_connection(conn)
        self.removeItem(node)
        if node in self.nodes:
            self.nodes.remove(node)
        self.mark_dirty()

    def delete_connection(self, connection):
        if connection in self.connections:
            # Remove from the canvas
            self.clear_input_quantity(connection)
            self.removeItem(connection.line_item)
            self.connections.remove(connection)
            self.mark_dirty()

    def clear_input_quantity(self, connection):
        if connection.target_node and hasattr(connection.target_node, 'element_class') and \
                connection.target_node.element_class == "Process" and not connection.is_operator:
            connector = connection.target_node.input_connectors[connection.target_conn_index]
            connector.text_item.setVisible(False)
            connector.text_item.setPlainText("")


# ----------------------------------------------------------------------------
# GraphicsView: Implements zoom and panning
# ----------------------------------------------------------------------------
class GraphicsView(QGraphicsView):
    def __init__(self, scene, parent=None):
        super().__init__(scene, parent)
        self.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        self.setViewportUpdateMode(QGraphicsView.FullViewportUpdate)
        self.setTransformationAnchor(QGraphicsView.AnchorViewCenter)
        self.setResizeAnchor(QGraphicsView.AnchorViewCenter)
        self._panning = False
        self._pan_start = None
        self._keys_held = set()

        # Hide scrollbars
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

    def keyPressEvent(self, event):
        self._keys_held.add(event.key())
        super().keyPressEvent(event)

    def keyReleaseEvent(self, event):
        if event.key() in self._keys_held:
            self._keys_held.remove(event.key())
        super().keyReleaseEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.RightButton:
            self._panning = True
            self._pan_start = event.pos()
            self.viewport().setCursor(Qt.ClosedHandCursor)
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._panning:
            delta = event.pos() - self._pan_start
            self._pan_start = event.pos()
            self.horizontalScrollBar().setValue(self.horizontalScrollBar().value() - delta.x())
            self.verticalScrollBar().setValue(self.verticalScrollBar().value() - delta.y())
            event.accept()
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.RightButton and self._panning:
            self._panning = False
            self.viewport().unsetCursor()
            event.accept()
        else:
            super().mouseReleaseEvent(event)

    def wheelEvent(self, event):
        # Get current transformation matrix
        current_transform = self.transform()
        current_scale = current_transform.m11()  # Extract current scale factor

        # Calculate new scale factor
        angle = event.angleDelta().y()
        factor = 1 + (angle / 960)
        new_scale = current_scale * factor

        # Define zoom limits
        min_scale = 0.55  # Minimum zoom level
        max_scale = 2.5  # Maximum zoom level

        # Enforce limits
        if new_scale < min_scale:
            factor = min_scale / current_scale
        elif new_scale > max_scale:
            factor = max_scale / current_scale

        # Apply the limited scale
        self.scale(factor, factor)

    # timerEvent works with WASD)
    def timerEvent(self, event):
        move_step = 10
        if Qt.Key_W or Qt.Key_Up in self._keys_held:
            self.translate(0, move_step)
        if Qt.Key_S or Qt.Key_Down in self._keys_held:
            self.translate(0, -move_step)
        if Qt.Key_A or Qt.Key_Left in self._keys_held:
            self.translate(move_step, 0)
        if Qt.Key_D or Qt.Key_Right in self._keys_held:
            self.translate(-move_step, 0)


def main():
    app = QApplication(sys.argv)

    # Load and apply the QSS stylesheet
    qss_path = os.path.join(os.path.dirname(__file__), "assets", "style.qss")
    if os.path.exists(qss_path):
        with open(qss_path, "r") as f:
            app.setStyleSheet(f.read())

    win = MainWindow()
    win.showMaximized()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()


    node.request()