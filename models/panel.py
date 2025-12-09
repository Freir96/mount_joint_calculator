from models.point import Point


class Panel:
    def __init__(
        self,
        top_left: Point,
        bottom_right: Point = None,
        panel_height: float = 71.1,
        panel_width: float = 44.7,
    ):
        self.top_left = top_left
        if bottom_right is None:
            self.bottom_right = Point(
                top_left.x + panel_width, top_left.y + panel_height
            )
        self.panel_height = panel_height
        self.panel_width = panel_width
        self.supports: list[PanelMount] = []

    def add_support(self, support: "PanelMount"):
        self.supports.append(support)
        support.panel = self


class PanelMount:
    def __init__(self, position: Point, panel_rafter: "PanelRafter", panel: Panel):
        self.position = position
        self.panel_rafter = panel_rafter
        self.panel = panel

    def to_dict(self):
        return {"pos_x": self.position.x, "pos_y": self.position.y}


# Joints: Unique center positions of the connectors between panels.
class PanelJoint:
    def __init__(self, position: Point):
        self.panels: list[Panel] = []
        self.position = position

    def add_panel(self, panel: Panel):
        self.panels.append(panel)
        # remove duplicate panels
        self.panels = list(set(self.panels))

    def to_dict(self):
        return {
            "pos_x": self.position.x,
            "pos_y": self.position.y,
            "panels": len(self.panels),
        }
        pos_x = 0
        pos_y = 0
        if len(self.panels) == 2:
            pos_x = max(panel.top_left.x for panel in self.panels)
            # chose the top y position if the first panel is on the left
            if self.panels[0].top_left.x < self.panels[1].top_left.x:
                pos_y = self.panels[0].top_left.y
            else:
                pos_y = self.panels[1].top_left.y
        elif len(self.panels) > 2:
            # chose center between panels
            pos_x = sum(panel.top_left.x for panel in self.panels) / len(self.panels)
            pos_y = sum(panel.top_left.y for panel in self.panels) / len(self.panels)
        else:
            # TODO: raise error
            pass
        return {"pos_x": pos_x, "pos_y": pos_y, "panels": len(self.panels)}


class PanelRafter:
    def __init__(self, rafter_x_position: float):
        self.x_position = rafter_x_position
