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
from dialogs import *

# ----------------------------------------------------------------------------
# ArrowLineItem: One way arrow for normal connections
# ----------------------------------------------------------------------------
class ArrowLineItem(QGraphicsLineItem):
    def __init__(self, *args, connection=None, arrowSize=7, **kwargs):
        super().__init__(*args, **kwargs)
        self.arrowSize = arrowSize
        self.connection = connection  # Store reference to the ConnectionLine
        pen = QPen(QColor('black'), 2)
        pen.setCosmetic(True)
        self.setPen(pen)

        # Make item selectable
        self.setFlag(QGraphicsItem.ItemIsSelectable, True)
        self.setAcceptedMouseButtons(Qt.LeftButton)
        self.setZValue(-1)

    def paint(self, painter, option, widget):
        # Change color when selected
        if self.isSelected():
            self.setPen(QPen(QColor('gray'), 2))
        else:
            self.setPen(QPen(QColor('black'), 2))

        line = self.line()
        if line.length() == 0:
            return

        # Calculate angle of the line
        angle = math.atan2(-line.dy(), line.dx())

        # Calculate connector square dimensions
        connector_size = IOConnectorSquare.SIZE if hasattr(self.connection, 'target_node') else 10

        # Calculate offset to ensure the arrow tip is exactly at the connector's edge
        # For the target end (p2)
        offset_x = (connector_size / 2) * math.cos(angle)
        offset_y = -(connector_size / 2) * math.sin(angle)

        # Adjust the line's end point to stop at the edge of the connector square
        adjusted_p2 = QPointF(line.p2().x() - offset_x, line.p2().y() - offset_y)

        # Draw the line with adjusted end point
        adjusted_line = QLineF(line.p1(), adjusted_p2)
        painter.setPen(self.pen())
        painter.drawLine(adjusted_line)

        # Draw the arrowhead at the adjusted position
        arrowAngle = math.radians(30)
        arrowP1 = QPointF(
            adjusted_p2.x() - self.arrowSize * math.cos(angle - arrowAngle),
            adjusted_p2.y() + self.arrowSize * math.sin(angle - arrowAngle)
        )
        arrowP2 = QPointF(
            adjusted_p2.x() - self.arrowSize * math.cos(angle + arrowAngle),
            adjusted_p2.y() + self.arrowSize * math.sin(angle + arrowAngle)
        )
        painter.setBrush(QBrush(QColor('gray' if self.isSelected() else 'black')))
        painter.drawPolygon(*[adjusted_p2, arrowP1, arrowP2])

    def shape(self):
        path = QPainterPath()
        stroke = QPainterPathStroker()
        stroke.setWidth(2)  # Increase clickable area around the line
        path.moveTo(self.line().p1())
        path.lineTo(self.line().p2())
        return stroke.createStroke(path)


# ----------------------------------------------------------------------------
# DoubleArrowLineItem: Two way arrow for operator connections
# ----------------------------------------------------------------------------
class DoubleArrowLineItem(QGraphicsLineItem):
    def __init__(self, *args, connection=None, arrowSize=7, **kwargs):
        super().__init__(*args, **kwargs)
        self.arrowSize = arrowSize
        self.connection = connection
        pen = QPen(QColor('black'), 2)
        pen.setCosmetic(True)
        self.setPen(pen)

        # Make item selectable
        self.setFlag(QGraphicsItem.ItemIsSelectable, True)
        self.setAcceptedMouseButtons(Qt.LeftButton)
        self.setZValue(-1)

    def paint(self, painter, option, widget):
        # Change color when selected
        if self.isSelected():
            self.setPen(QPen(QColor('gray'), 2))
        else:
            self.setPen(QPen(QColor('black'), 2))

        line = self.line()
        if line.length() == 0:
            return

        # Calculate angle of the line
        angle = math.atan2(-line.dy(), line.dx())

        # Get connector square dimensions
        connector_size = OperatorConnectorSquare.SIZE if hasattr(self.connection, 'target_node') else 10

        # Calculate offsets to ensure arrow tips are exactly at connector edges
        offset_x = (connector_size / 2) * math.cos(angle)
        offset_y = -(connector_size / 2) * math.sin(angle)

        # Adjust both end points to stop at connector edges
        adjusted_p2 = QPointF(line.p2().x() - offset_x, line.p2().y() - offset_y)
        adjusted_p1 = QPointF(line.p1().x() + offset_x, line.p1().y() + offset_y)

        # Draw the line with both adjusted end points
        adjusted_line = QLineF(adjusted_p1, adjusted_p2)
        painter.setPen(self.pen())
        painter.drawLine(adjusted_line)

        # Draw arrowheads
        arrowAngle = math.radians(30)
        arrow_color = QColor('gray' if self.isSelected() else 'black')

        # Arrowhead at end point (p2)
        arrowP1 = QPointF(
            adjusted_p2.x() - self.arrowSize * math.cos(angle - arrowAngle),
            adjusted_p2.y() + self.arrowSize * math.sin(angle - arrowAngle)
        )
        arrowP2 = QPointF(
            adjusted_p2.x() - self.arrowSize * math.cos(angle + arrowAngle),
            adjusted_p2.y() + self.arrowSize * math.sin(angle + arrowAngle)
        )

        # Arrowhead at start point (p1)
        arrowP3 = QPointF(
            adjusted_p1.x() + self.arrowSize * math.cos(angle - arrowAngle),
            adjusted_p1.y() - self.arrowSize * math.sin(angle - arrowAngle)
        )
        arrowP4 = QPointF(
            adjusted_p1.x() + self.arrowSize * math.cos(angle + arrowAngle),
            adjusted_p1.y() - self.arrowSize * math.sin(angle + arrowAngle)
        )

        # Draw the arrowheads
        painter.setBrush(QBrush(arrow_color))
        painter.drawPolygon(*[adjusted_p2, arrowP1, arrowP2])
        painter.drawPolygon(*[adjusted_p1, arrowP3, arrowP4])

    def shape(self):
        path = QPainterPath()
        stroke = QPainterPathStroker()
        stroke.setWidth(2)  # Increase clickable area around the line
        path.moveTo(self.line().p1())
        path.lineTo(self.line().p2())
        return stroke.createStroke(path)

# ----------------------------------------------------------------------------
# ConnectionLine: Holds connection data and uses a line item for display
# ----------------------------------------------------------------------------
class ConnectionLine:
    def __init__(self, source_node, source_node_id, source_conn_index, line_item, input_quantity=1):
        self.source_node = source_node
        self.source_node_id = source_node_id
        self.source_conn_index = source_conn_index
        self.target_node = None
        self.target_conn_index = None
        self.line_item = line_item
        self.is_operator = False
        self.input_quantity = input_quantity

    def set_target(self, target_node, target_node_id, target_conn_index):
        self.target_node = target_node
        self.target_node_id = target_node_id
        self.target_conn_index = target_conn_index
        self.update_line()

    def update_line(self):
        if not self.line_item or not self.line_item.scene():
            return
        src_pt = self.source_connector_scene_pos()
        if self.target_node:
            tgt_pt = self.target_connector_scene_pos()
        else:
            return
        self.line_item.setLine(src_pt.x(), src_pt.y(), tgt_pt.x(), tgt_pt.y())

    def source_connector_scene_pos(self):
        if not self.is_operator:
            return self.source_node.output_connectors[self.source_conn_index].scenePos()
        else:
            return self.source_node.operator_connector.scenePos()

    def target_connector_scene_pos(self):
        if not self.is_operator:
            return self.target_node.input_connectors[self.target_conn_index].scenePos()
        else:
            return self.target_node.operator_connector.scenePos()

    def __str__(self):
        return f'({self.source_node.io_config}) -> ({self.target_node.io_config})'

# ----------------------------------------------------------------------------
# IOConnectorSquare: For normal I/O connections
# Green for input
# Orange for output
# ----------------------------------------------------------------------------
class IOConnectorSquare(QGraphicsRectItem):
    # Square side size (px)
    SIZE = 10

    def __init__(self, parent_node, index, is_input=True):
        super().__init__(-IOConnectorSquare.SIZE / 2, -IOConnectorSquare.SIZE / 2,
                         IOConnectorSquare.SIZE, IOConnectorSquare.SIZE)
        self.parent_node = parent_node
        self.index = index
        self.is_input = is_input
        pen = QPen(Qt.black)
        self.setPen(pen)
        brush = QBrush(QColor('green' if is_input else 'orange'))
        self.setBrush(brush)
        self.setCursor(Qt.PointingHandCursor)
        self.setAcceptHoverEvents(True)
        self.setAcceptedMouseButtons(Qt.LeftButton)
        self.setZValue(100)

        # Input quantity text item
        self.text_item = QGraphicsTextItem(self)
        self.text_item.setDefaultTextColor(Qt.black)
        self.text_item.setZValue(101)

        rect = self.boundingRect()
        text_rect = self.text_item.boundingRect()
        x = rect.center().x() - text_rect.width() / 2 + 10
        y = rect.center().y() - text_rect.height() / 2
        self.text_item.setPos(x, y)

        self.text_item.setVisible(False)  # Initially hidden

    def shape(self):
        path = QPainterPath()
        extra = 8  # Increases hit-box size
        path.addRect(-IOConnectorSquare.SIZE / 2 - extra / 2,
                     -IOConnectorSquare.SIZE / 2 - extra / 2,
                     IOConnectorSquare.SIZE + extra,
                     IOConnectorSquare.SIZE + extra)
        return path

    def mousePressEvent(self, event):
        self.scene().handle_connector_click(self)
        event.accept()

# ----------------------------------------------------------------------------
# OperatorConnectorSquare: For operator connections (blue square)
# ----------------------------------------------------------------------------
class OperatorConnectorSquare(QGraphicsRectItem):
    # Square side size (px)
    SIZE = 10

    def __init__(self, parent_node, index=0):
        super().__init__(-OperatorConnectorSquare.SIZE / 2, -OperatorConnectorSquare.SIZE / 2,
                         OperatorConnectorSquare.SIZE, OperatorConnectorSquare.SIZE)
        self.parent_node = parent_node
        self.index = index
        self.is_operator = True
        pen = QPen(Qt.black)
        self.setPen(pen)
        brush = QBrush(QColor('blue'))
        self.setBrush(brush)
        self.setCursor(Qt.PointingHandCursor)
        self.setAcceptHoverEvents(True)
        self.setAcceptedMouseButtons(Qt.LeftButton)
        self.setZValue(100)

    def shape(self):
        path = QPainterPath()
        extra = 8  # Increases hit-box size
        path.addRect(-OperatorConnectorSquare.SIZE / 2 - extra / 2,
                     -OperatorConnectorSquare.SIZE / 2 - extra / 2,
                     OperatorConnectorSquare.SIZE + extra,
                     OperatorConnectorSquare.SIZE + extra)
        return path

    def mousePressEvent(self, event):
        self.scene().handle_connector_click(self)
        event.accept()


# ----------------------------------------------------------------------------
# ElementSquare: Represents a Process element
# Always (128px by 128px)
# ----------------------------------------------------------------------------
class ElementSquare(QGraphicsRectItem):
    # Square side size (px)
    BASE_SIZE = 130

    def __init__(self, scene, io_config, name, image_filename, element_class, file_name, node_id):
        super().__init__(-ElementSquare.BASE_SIZE / 2, -ElementSquare.BASE_SIZE / 2, ElementSquare.BASE_SIZE,
                         ElementSquare.BASE_SIZE)

        # Self parameters
        self.scene_ref = scene
        self.io_config = io_config
        self.name = name
        self.element_class = element_class
        self.file_name = file_name
        self.node_id = node_id

        # Load and scale the icon image from assets/images
        self.pixmap = QPixmap("assets/images/" + image_filename)
        if self.pixmap.isNull():
            print(f"Error: Unable to load image assets/images/{image_filename}")
        else:
            # Scale to 64x64, keeping aspect ratio, smooth transformation
            self.pixmap = self.pixmap.scaled(128, 128, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.image_item = QGraphicsPixmapItem(self.pixmap, self)

        # Center the image
        self.image_item.setOffset(-self.pixmap.width() / 2, -self.pixmap.height() / 2)
        self.setPen(QPen(Qt.transparent, 2))

        # Allow dragging and selection
        self.setFlag(QGraphicsItem.ItemIsMovable, True)
        self.setFlag(QGraphicsItem.ItemIsSelectable, True)
        self.setFlag(QGraphicsItem.ItemSendsGeometryChanges, True)

        # Create normal I/O connectors
        self.input_connectors = []
        for i in range(int(io_config.split('|')[0])):
            y = self._lerp(-40, 40, i, int(io_config.split('|')[0]))
            conn = IOConnectorSquare(self, i, is_input=True)
            conn.setParentItem(self)
            conn.setPos(-ElementSquare.BASE_SIZE / 2, y)
            self.input_connectors.append(conn)

        self.output_connectors = []
        for i in range(int(io_config.split('|')[1])):
            y = self._lerp(-40, 40, i, int(io_config.split('|')[1]))
            conn = IOConnectorSquare(self, i, is_input=False)
            conn.setParentItem(self)
            conn.setPos(ElementSquare.BASE_SIZE / 2, y)
            self.output_connectors.append(conn)

        # Creates operator connector
        if self.element_class != "Buffer":
            self.operator_connector = OperatorConnectorSquare(self)
            self.operator_connector.setParentItem(self)
            self.operator_connector.setPos(0, -ElementSquare.BASE_SIZE / 2)
        else:
            self.operator_connector = None

        # Add a label below the image
        self.label = QGraphicsTextItem(self.name, self)
        self.label.setDefaultTextColor(Qt.black)
        label_rect = self.label.boundingRect()
        self.label.setPos(-label_rect.width() / 2, ElementSquare.BASE_SIZE / 2 - 0.1 * label_rect.height())

    def contextMenuEvent(self, event):
        menu = QMenu()
        delete_action = menu.addAction("Delete")
        properties_action = menu.addAction("Properties")
        action = menu.exec_(event.screenPos())

        main_window = QApplication.activeWindow()
        if action == delete_action:
            main_window.scene.delete_node(self)
        elif action == properties_action:
            dialog = AddEditElementDialog(main_window, element_data=self._load_element_data())
            if dialog.exec_() == QDialog.Accepted:
                new_element = dialog.get_element_data()
                element_folder = os.path.join("data", "elements")
                path = os.path.join(element_folder, self.file_name)
                with open(path, "w") as f:
                    json.dump(new_element, f, indent=4)
                main_window.update_scene_element(self.file_name, new_element)
                main_window.load_elements()

    def _load_element_data(self):
        element_folder = os.path.join("data", "elements")
        path = os.path.join(element_folder, self.file_name)
        if not os.path.exists(path):
            return None
        with open(path, "r") as f:
            return json.load(f)

    def _lerp(self, start, end, i, total):
        if total <= 1:
            return (start + end) / 2
        return start + (end - start) * (i / (total - 1))

    def __str__(self):
        return self.name

    # Updates the connection lines
    def itemChange(self, change, value):
        if change == QGraphicsItem.ItemPositionHasChanged:
            for c in self.scene_ref.connections:
                if c.source_node == self or c.target_node == self:
                    c.update_line()
        return super().itemChange(change, value)


# ----------------------------------------------------------------------------
# OperatorElement: Represents an operator element
# Always (128px by 128px)
# ----------------------------------------------------------------------------
class OperatorElement(QGraphicsRectItem):
    # Square size
    BASE_SIZE = 130

    def __init__(self, scene, name, image_filename, file_name, node_id):

        super().__init__(-OperatorElement.BASE_SIZE / 2, -OperatorElement.BASE_SIZE / 2,
                         OperatorElement.BASE_SIZE, OperatorElement.BASE_SIZE)

        # Self parameters
        self.scene_ref = scene
        self.io_config = "OP"
        self.name = name
        self.file_name = file_name
        self.node_id = node_id

        # Loads the icon image from assets/images
        self.pixmap = QPixmap("assets/images/" + image_filename)
        if self.pixmap.isNull():
            print(f"Error: Unable to load image assets/images/{image_filename}")
        self.image_item = QGraphicsPixmapItem(self.pixmap, self)

        # Center the image
        self.image_item.setOffset(-self.pixmap.width() / 2, -self.pixmap.height() / 2)
        self.setPen(QPen(Qt.transparent, 1))

        # Allow dragging and selection
        self.setFlag(QGraphicsItem.ItemIsMovable, True)
        self.setFlag(QGraphicsItem.ItemIsSelectable, True)
        self.setFlag(QGraphicsItem.ItemSendsGeometryChanges, True)

        # Create operator connector at the bottom center.
        self.operator_connector = OperatorConnectorSquare(self)
        self.operator_connector.setParentItem(self)
        self.operator_connector.setPos(0, OperatorElement.BASE_SIZE / 2)

        # Add a label below the image
        self.label = QGraphicsTextItem(self.name, self)
        self.label.setDefaultTextColor(Qt.black)
        label_rect = self.label.boundingRect()
        self.label.setPos(-label_rect.width() / 2, -OperatorElement.BASE_SIZE / 2 - 1 * label_rect.height())

    def __str__(self):
        return self.name

    # Updates the connection lines
    def itemChange(self, change, value):
        if change == QGraphicsItem.ItemPositionHasChanged:
            for c in self.scene_ref.connections:
                if c.source_node == self or c.target_node == self:
                    c.update_line()
        return super().itemChange(change, value)