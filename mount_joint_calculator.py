from typing import List, Set
from models.point import Point
from models.panel import Panel
from models.panel import PanelMount
from models.panel import PanelJoint
from models.panel import PanelRafter
import json
import os

class MountJointCalculator:
    def __init__(self, panels: List[Panel]):
        self.panels = panels
        self.mounts: list[PanelMount] = list()
        self.joints: list[PanelJoint] = list()
        self.rafters: list[PanelRafter] = list()        

    '''
        Rafter Alignment: Supports can only be placed where a rafter exists.
        Edge Clearance: A support cannot be placed closer than 2 units from the left or right edge
        of the panel.
        Cantilever Limit: The first and last support of a continuous segment of panels cannot be
        further than 16 units from the panel's respective edge.
        Span Limit: The distance between any two consecutive supports on a single panel cannot
        exceed 48 units.
    '''
    def calculate_mounts(self):
        for panel in self.panels:
            for rafter in self.rafters:
                if panel.top_left.x < rafter.x_position < panel.top_left.x + panel.panel_width:
                    self.mounts.add(PanelMount(Point(rafter.x_position, panel.top_left.y), rafter, panel))


    # Rafters are vertical lines spaced 16 units apart
    def calculate_rafters(self):
        first_rafter_x_position = 0
        min_x_position = min(panel.top_left.x for panel in self.panels)
        max_x_position = max(panel.top_left.x for panel in self.panels) - 2
        # Edge Clearance
        first_rafter_x_position = min_x_position + 2
        current_rafter_x_position = first_rafter_x_position
        
        while current_rafter_x_position < max_x_position:
            self.rafters.add(PanelRafter(current_rafter_x_position))
            current_rafter_x_position += 16
        

            
    '''
        Horizontal Connection: A joint is required between two side-by-side panels if the
        horizontal distance (gap) between them is less than 1 unit.
        Shared Connections (Grid Layout): In a multi-row layout, joints can be shared between
        rows. If the vertical gap between rows is minimal (adjacent borders), a single joint can
        connect up to 4 panels (joining the bottom corners of the upper row and the top corners of
        the lower row).
    '''
    def calculate_joints(self):
        for panel in self.panels:
            for panel2 in self.panels:
                horizontal_distance = abs(panel.top_left.x - panel2.top_left.x)
                vertical_distance = abs(panel.top_left.y - panel2.top_left.y)
                if horizontal_distance < 1 and vertical_distance == 0:
                    self.joints.append(PanelJoint())
                    self.joints[-1].add_panel(panel)
                    self.joints[-1].add_panel(panel2)

    def save_to_file(self, output_file: str="./output.json"):
        if not output_file.endswith(".json"):
            output_file += ".json"
        print(f"Saving to {output_file}")
        with open(output_file, "w") as f:
            json.dump({"mounts": [mount.to_dict() for mount in self.mounts], "joints": [joint.to_dict() for joint in self.joints]}, f)
        print(f"Saved to {output_file}")

if __name__ == "__main__":
    #command line arguments
    import sys
    if len(sys.argv) < 2:
        print("Usage: python mount_joint_calculator.py <input_file>")
        sys.exit(1)
    input_file = sys.argv[1]
    print(f"Loading panels from {input_file}")
    if not os.path.exists(input_file):
        print(f"File {input_file} does not exist.")
        sys.exit(1)
    if not input_file.endswith(".json"):
        print(f"File {input_file} is not a json file.")
        sys.exit(1)
    with open(input_file, "r") as f:
        data = json.load(f)
    
    panels = [Panel(Point(panel["x"], panel["y"])) for panel in data["panels"]]
    mount_joint_calculator = MountJointCalculator(panels)
    mount_joint_calculator.calculate_mounts()
    mount_joint_calculator.calculate_joints()
    mount_joint_calculator.save_to_file()
