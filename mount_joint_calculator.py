import argparse
from typing import Dict
import math
from typing import List, Set
from models.point import Point
from models.panel import Panel
from models.panel import PanelMount
from models.panel import PanelJoint
from models.panel import PanelRafter
import json
import os


class MountJointCalculator:
    RAFTER_SPACING = 16.0
    EDGE_CLEARANCE = 2.0
    CANTILEVER_LIMIT = 16.0
    SPAN_LIMIT = 48.0
    H_GAP_FOR_JOINT = 1.0
    V_GAP_LIMIT = 0.5

    def __init__(self, panels: List[Panel]):
        self.panels = panels
        self.mounts: Set[PanelMount] = set()
        self.joints: Set[PanelJoint] = set()
        self.rafters: Set[PanelRafter] = set()
        self.rafter_start_x = 0

    """
        Rafter Alignment: Supports can only be placed where a rafter exists.
        Edge Clearance: A support cannot be placed closer than 2 units from the left or right edge
        of the panel.
        Cantilever Limit: The first and last support of a continuous segment of panels cannot be
        further than 16 units from the panel's respective edge.
        Span Limit: The distance between any two consecutive supports on a single panel cannot
        exceed 48 units.
    """

    def calculate_mounts(self):
        self.calculate_rafters()
        rafter_coords = sorted([r.x_position for r in self.rafters])
        last_rafter_x = rafter_coords[-1]

        for panel in self.panels:
            panel_mount_y_top = panel.top_left.y
            panel_mount_y_bottom = panel.bottom_right.y

            valid_x_start = panel.top_left.x + self.EDGE_CLEARANCE
            valid_x_end = panel.top_left.x + panel.panel_width - self.EDGE_CLEARANCE

            possible_rafters_x = [
                x for x in rafter_coords if valid_x_start <= x <= valid_x_end
            ]

            if not possible_rafters_x:
                continue

            final_mount_x: List[float] = []

            first_mount_x = None
            for x in possible_rafters_x:
                if x - panel.top_left.x <= self.CANTILEVER_LIMIT:
                    first_mount_x = x
                    break

            if first_mount_x is None:
                continue

            final_mount_x.append(first_mount_x)
            current_x = first_mount_x

            while True and current_x < last_rafter_x:  # infinite loop protection
                last_mount_x = current_x
                next_x = None
                remaining_rafters = [x for x in possible_rafters_x if x > current_x]

                for x in reversed(remaining_rafters):
                    span = x - current_x

                    if span <= self.SPAN_LIMIT:
                        if not remaining_rafters or (
                            panel.top_left.x + panel.panel_width - x
                            <= self.CANTILEVER_LIMIT
                        ):
                            next_x = x
                            break
                        next_x = x
                        break

                if next_x is not None and next_x > current_x:
                    final_mount_x.append(next_x)
                    current_x = next_x
                else:
                    remaining_distance_to_end = (
                        panel.top_left.x + panel.panel_width - current_x
                    )

                    if remaining_distance_to_end > self.CANTILEVER_LIMIT:
                        last_mount_x = None
                        for x in reversed(possible_rafters_x):
                            if (
                                panel.top_left.x + panel.panel_width - x
                                <= self.CANTILEVER_LIMIT
                                and x > current_x
                            ):
                                last_mount_x = x
                                break

                        if last_mount_x is not None:
                            final_mount_x.append(last_mount_x)

                    break

            for x in set(final_mount_x):
                rafter = next(
                    (raf for raf in self.rafters if abs(raf.x_position - x) < 0.001),
                    None,
                )
                if rafter:
                    self.mounts.add(
                        PanelMount(Point(x, panel_mount_y_top), rafter, panel)
                    )
                    self.mounts.add(
                        PanelMount(Point(x, panel_mount_y_bottom), rafter, panel)
                    )

    def get_panels_dict(self):
        panels_by_y: Dict[float, List[Panel]] = {}
        for panel in self.panels:
            panels_by_y.setdefault(panel.top_left.y, []).append(panel)
        return panels_by_y

    # Rafters are vertical lines spaced 16 units apart
    def calculate_rafters(self):
        min_x_position = min(panel.top_left.x for panel in self.panels)
        max_x_position = max(
            panel.top_left.x + panel.panel_width for panel in self.panels
        )

        start_diff = min_x_position - self.rafter_start_x
        start_point = (
            math.ceil(start_diff / self.RAFTER_SPACING) if start_diff > 0 else 0
        )

        # Edge Clearance
        while True:
            rafter_x = self.rafter_start_x + start_point * self.RAFTER_SPACING
            if rafter_x > max_x_position:
                break
            self.rafters.add(PanelRafter(rafter_x))
            start_point += 1

    """
        Horizontal Connection: A joint is required between two side-by-side panels if the
        horizontal distance (gap) between them is less than 1 unit.
        Shared Connections (Grid Layout): In a multi-row layout, joints can be shared between
        rows. If the vertical gap between rows is minimal (adjacent borders), a single joint can
        connect up to 4 panels (joining the bottom corners of the upper row and the top corners of
        the lower row).
    """

    def calculate_joints(self):
        panels_by_y = self.get_panels_dict()
        sorted_y_starts = sorted(panels_by_y.keys())

        # horizontal joints
        for y_start in sorted_y_starts:
            row_panels = panels_by_y[y_start]
            row_panels.sort(key=lambda p: p.top_left.x)

            for i in range(len(row_panels) - 1):
                panel1 = row_panels[i]
                panel2 = row_panels[i + 1]

                horizontal_gap = panel2.top_left.x - (
                    panel1.top_left.x + panel1.panel_width
                )

                if 0 < horizontal_gap < self.H_GAP_FOR_JOINT:
                    joint_x = (
                        panel1.top_left.x + panel1.panel_width + horizontal_gap / 2.0
                    )
                    joint_y = panel1.top_left.y + panel1.panel_height / 2.0

                    new_joint = PanelJoint(Point(joint_x, joint_y))
                    new_joint.add_panel(panel1)
                    new_joint.add_panel(panel2)
                    self.joints.add(new_joint)
        # shared joints
        for i in range(len(sorted_y_starts) - 1):
            y_top = sorted_y_starts[i]
            y_bottom = sorted_y_starts[i + 1]

            upper_row = panels_by_y[y_top]
            lower_row = panels_by_y[y_bottom]

            vertical_gap = y_bottom - (y_top + upper_row[0].panel_height)

            if 0 <= vertical_gap <= self.V_GAP_LIMIT:
                shared_y = y_top + upper_row[0].panel_height + vertical_gap / 2.0

                all_relevant_x: Set[float] = set()

                for p in upper_row + lower_row:
                    all_relevant_x.add(p.top_left.x)
                    all_relevant_x.add(p.top_left.x + p.panel_width)

                negligible_gap = 0.001
                for joint in self.joints:
                    if (
                        abs(
                            joint.position.y - (y_top + upper_row[0].panel_height / 2.0)
                        )
                        < negligible_gap
                    ):
                        all_relevant_x.add(joint.position.x)

                for x in all_relevant_x:
                    is_covered_above = any(
                        p.top_left.x <= x <= p.top_left.x + p.panel_width
                        for p in upper_row
                    )
                    is_covered_below = any(
                        p.top_left.x <= x <= p.top_left.x + p.panel_width
                        for p in lower_row
                    )

                    if is_covered_above and is_covered_below:
                        new_joint = PanelJoint(Point(x, shared_y))
                        self.joints.add(new_joint)
                print(all_relevant_x)

    def draw_results(self, output_file: str = "panels_layout.png"):
        """
        Draws the solar panels layout

        :param output_file: The filename to save the plot image.
        """
        import matplotlib.pyplot as plt
        import matplotlib.patches as patches

        if not self.panels:
            print("No panels loaded to draw.")
            return

        fig, ax = plt.subplots(figsize=(12, 8))

        panel_min_x = float("inf")
        panel_max_x = float("-inf")
        panel_max_y = float("-inf")

        for i, panel in enumerate(self.panels):
            rect = patches.Rectangle(
                (panel.top_left.x, panel.top_left.y),
                panel.panel_width,
                panel.panel_height,
                linewidth=1,
                edgecolor="black",
                label="Panel" if i == 0 else "",
            )
            ax.add_patch(rect)

            panel_min_x = min(panel_min_x, panel.top_left.x)
            panel_max_x = max(panel_max_x, panel.top_left.x + panel.panel_width)
            panel_max_y = max(panel_max_y, panel.top_left.y + panel.panel_height)

            ax.text(
                panel.top_left.x + panel.panel_width / 2,
                panel.top_left.y + panel.panel_height / 2,
                str(i + 1),
                ha="center",
                va="center",
                fontsize=8,
                color="black",
            )

        rafter_x_coords = sorted([r.x_position for r in self.rafters])
        for x in rafter_x_coords:
            ax.axvline(
                x=x,
                color="gray",
                linestyle="--",
                linewidth=1.5,
                alpha=0.7,
                zorder=10,
                label="Rafter" if x == rafter_x_coords[0] else "",
            )

        mount_x = [m.position.x for m in self.mounts]
        mount_y = [m.position.y for m in self.mounts]
        ax.scatter(
            mount_x,
            mount_y,
            color="black",
            s=30,
            marker="o",
            zorder=3,
            label="Mount",
        )

        joint_x = [j.position.x for j in self.joints]
        joint_y = [j.position.y for j in self.joints]
        ax.scatter(
            joint_x,
            joint_y,
            color="grey",
            s=50,
            marker="s",
            zorder=2,
            label="Joint",
        )

        ax.set_title("Solar Panels Layout", fontsize=16)
        ax.set_xlabel("X", fontsize=12)
        ax.set_ylabel("Y", fontsize=12)

        ax.set_xlim(panel_min_x - 5, panel_max_x + 5)
        ax.set_ylim(min(p.top_left.y for p in self.panels) - 5, panel_max_y + 5)

        ax.set_aspect("equal", adjustable="box")
        ax.grid(True, linestyle=":", alpha=0.5)
        ax.legend(loc="upper right")

        plt.savefig(output_file, dpi=300)
        print(f"Layout visualized and saved to {output_file}")
        plt.close(fig)

    def save_to_file(self, output_file: str = "./output.json"):
        if not output_file.endswith(".json"):
            output_file += ".json"
        print(f"Saving to {output_file}")
        with open(output_file, "w") as f:
            json.dump(
                {
                    "mounts": [mount.to_dict() for mount in self.mounts],
                    "joints": [joint.to_dict() for joint in self.joints],
                },
                f,
                indent=4,
            )
        print(f"Saved to {output_file}")


if __name__ == "__main__":
    # command line arguments
    import sys

    parser = argparse.ArgumentParser(
        prog="ProgramName",
        description="What the program does",
        epilog="Text at the bottom of help",
    )
    parser.add_argument("-i", "--input", help="Input file (json)", required=True)
    parser.add_argument(
        "-o", "--output", help="Output file (json)", default="./output.json"
    )
    parser.add_argument("-d", "--draw", help="Draw diagram to file (png)")
    # python mount_joint_calculator.py -i <input_file> -o <output_file> -d <draw_file>
    if len(sys.argv) < 2:
        parser.print_help()
        sys.exit(1)
    input_file = parser.parse_args().input
    output_file = parser.parse_args().output
    draw_file = parser.parse_args().draw
    print(f"Loading panels from {input_file}")
    if not os.path.exists(input_file):
        print(f"File {input_file} does not exist.")
        sys.exit(1)
    if not input_file.endswith(".json"):
        print(f"File {input_file} is not a json file.")
        sys.exit(1)
    with open(input_file, "r") as f:
        data = json.load(f)
    if not data.get("panels"):
        print("No panels found in the input file.")
        sys.exit(1)

    panels = [Panel(Point(panel["x"], panel["y"])) for panel in data["panels"]]
    mount_joint_calculator = MountJointCalculator(panels)
    mount_joint_calculator.calculate_mounts()
    mount_joint_calculator.calculate_joints()
    mount_joint_calculator.save_to_file(output_file)
    if draw_file:
        mount_joint_calculator.draw_results(draw_file)
