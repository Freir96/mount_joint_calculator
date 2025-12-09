import unittest
from models.point import Point
from models.panel import Panel
from models.panel import PanelJoint
from models.panel import PanelMount
from mount_joint_calculator import MountJointCalculator
import traceback

example_data = [
    {"x": 0, "y": 0},
    {"x": 45.05, "y": 0},
    {"x": 90.1, "y": 0},
    {"x": 0, "y": 71.6},
    {"x": 135.15, "y": 0},
    {"x": 135.15, "y": 71.6},
    {"x": 0, "y": 143.2},
    {"x": 45.05, "y": 143.2},
    {"x": 135.15, "y": 143.2},
    {"x": 90.1, "y": 143.2},
]


class TestMountJointCalculator(unittest.TestCase):
    def setUp(self, calculator: MountJointCalculator):
        self.calculator = calculator

    """
        Rafter Alignment: Supports can only be placed where a rafter exists.
        Edge Clearance: A support cannot be placed closer than 2 units from the left or right edge
        of the panel.
        Cantilever Limit: The first and last support of a continuous segment of panels cannot be
        further than 16 units from the panel's respective edge.
        Span Limit: The distance between any two consecutive supports on a single panel cannot
        exceed 48 units.
    """

    def test_mounts(self):
        # assert that the mounts are calculated correctly
        self.test_mounts_edge_clearance()
        self.test_mounts_cantilever_limit()
        self.test_mounts_span_limit()

    def test_mounts_rafter_alignment(self):
        # search for matching x values in rafters
        mismatched_mounts = []
        rafter_x_coords = [rafter.x_position for rafter in self.calculator.rafters]

        for mount in self.calculator.mounts:
            if mount.position.x not in rafter_x_coords:
                mismatched_mounts.append(mount)
        self.assertEqual(len(mismatched_mounts), 0)

    def test_mounts_edge_clearance(self):
        for mount in self.calculator.mounts:
            panel_left_edge = mount.panel.top_left.x
            panel_right_edge = mount.panel.bottom_right.x
            self.assertGreaterEqual(mount.position.x, panel_left_edge + 2)
            self.assertLessEqual(mount.position.x, panel_right_edge - 2)

    def get_panel_rows(self):
        panel_rows: list[list[Panel]] = [[]]
        y_coords: list[float] = [panel.top_left.y for panel in self.calculator.panels]
        y_coords.sort()
        y_coords = list(set(y_coords))
        for y_coord in y_coords:
            panel_rows.append([])
        for panel in self.calculator.panels:
            for i in range(len(panel_rows)):
                if panel.top_left.y == y_coords[i]:
                    panel_rows[i].append(panel)
                    break
        return panel_rows

    def test_mounts_cantilever_limit(self):
        panel_rows = self.get_panel_rows()
        for panel_row in panel_rows:
            panel_row.sort(key=lambda panel: panel.top_left.x)
            for i in range(len(panel_row)):
                if i == 0:
                    continue
                elif i == len(panel_row) - 1:
                    continue
                else:
                    self.assertLessEqual(
                        panel_row[i].top_left.x, panel_row[i + 1].top_left.x + 16
                    )
                    self.assertGreaterEqual(
                        panel_row[i].top_left.x, panel_row[i - 1].top_left.x - 16
                    )

    def test_mounts_span_limit(self):
        for panel in self.calculator.panels:
            for i in range(len(panel.supports)):
                if i == 0:
                    continue
                elif i == len(panel.supports) - 1:
                    continue
                else:
                    self.assertLessEqual(
                        panel.supports[i].position.x,
                        panel.supports[i + 1].position.x + 48,
                    )
                    self.assertGreaterEqual(
                        panel.supports[i].position.x,
                        panel.supports[i - 1].position.x - 48,
                    )

    """
        Horizontal Connection: A joint is required between two side-by-side panels if the
        horizontal distance (gap) between them is less than 1 unit.

        Shared Connections (Grid Layout): In a multi-row layout, joints can be shared between
        rows. If the vertical gap between rows is minimal (adjacent borders), a single joint can
        connect up to 4 panels (joining the bottom corners of the upper row and the top corners of
        the lower row).

    """

    def test_joints(self):
        self.test_joints_horizontal_connection()
        self.test_joints_shared_connections()

    def test_joints_horizontal_connection(self):
        panel_rows: list[list[Panel]] = self.get_panel_rows()
        for panel_row in panel_rows:
            if len(panel_row) < 2:
                continue
            row_connections = []
            print(panel_row[0].top_left.y)
            for connection in self.calculator.joints:
                print(connection.position.x)
                if connection.position.x == panel_row[0].top_left.x:
                    row_connections.append(connection)
            for i in range(len(row_connections)):
                if i == 0:
                    continue
                elif i == len(row_connections) - 1:
                    continue
                else:
                    self.assertLessEqual(
                        row_connections[i].position.x,
                        row_connections[i + 1].position.x + 1,
                    )
                    self.assertGreaterEqual(
                        row_connections[i].position.x,
                        row_connections[i - 1].position.x - 1,
                    )

    def test_joints_shared_connections(self):
        for connection in self.calculator.joints:
            # check number of panels connected to the joint
            self.assertLessEqual(len(connection.panels), 4)
            # Test horizontal connection exists
            left_panel = min(connection.panels, key=lambda panel: panel.top_left.x)
            right_panel = max(connection.panels, key=lambda panel: panel.top_left.x)
            if left_panel.top_left.x == right_panel.top_left.x:
                horizontal_gap = abs(left_panel.top_left.x - right_panel.top_left.x)
                self.assertLessEqual(horizontal_gap, 1)
            # Test vertical connection exists
            top_panel = min(connection.panels, key=lambda panel: panel.top_left.y)
            bottom_panel = max(connection.panels, key=lambda panel: panel.top_left.y)
            if top_panel.top_left.y == bottom_panel.top_left.y:
                vertical_gap = abs(top_panel.top_left.y - bottom_panel.top_left.y)
                self.assertLessEqual(vertical_gap, 0.5)


if __name__ == "__main__":
    try:
        panels = []
        for i in range(0, len(example_data), 2):
            top_left = Point(example_data[i]["x"], example_data[i]["y"])
            panels.append(Panel(top_left))
        mount_joint_calculator = MountJointCalculator(panels)
        mount_joint_calculator.calculate_mounts()
        mount_joint_calculator.calculate_joints()
        test = TestMountJointCalculator()
        test.setUp(mount_joint_calculator)
        test.test_mounts()
        test.test_joints()
    except Exception as e:
        print("The following error occurred while running the tests:", e)
        print(traceback.format_exc())
