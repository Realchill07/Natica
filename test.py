
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk


class Testing(Gtk.Application):

    def __init__(self):
        super().__init__(application_id="com.example.testing")

        # Store checkbox states for individual objects
        self.object_states = {
            "A": False,
            "B": False,
            "C": False
        }

    def do_activate(self):
        window = Gtk.ApplicationWindow(application=self)
        window.set_title("Right Click Menu Test")
        window.set_default_size(400, 300)

        box = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=10
        )
        box.set_margin_top(20)
        box.set_margin_start(20)

        # Create multiple objects
        for object_id in ["A", "B", "C"]:

            button = Gtk.Button(label=f"Object {object_id}")

            # Create a right-click gesture
            gesture = Gtk.GestureClick()
            gesture.set_button(3)

            gesture.connect(
                "pressed",
                self.show_context_menu,
                object_id
            )

            button.add_controller(gesture)
            box.append(button)

        window.set_child(box)
        window.present()

    def show_context_menu(self, gesture, n_press, x, y, object_id):

        # Create a new popover
        popover = Gtk.Popover()

        menu_box = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=5
        )
        menu_box.set_margin_top(10)
        menu_box.set_margin_bottom(10)
        menu_box.set_margin_start(10)
        menu_box.set_margin_end(10)

        # Create checkbox
        checkbox = Gtk.CheckButton(label="Enable feature")

        # Restore saved state for this object
        checkbox.set_active(self.object_states[object_id])

        # Connect callback
        checkbox.connect(
            "toggled",
            self.checkbox_callback,
            object_id
        )

        menu_box.append(checkbox)
        popover.set_child(menu_box)

        # Attach popover to the clicked widget
        widget = gesture.get_widget()
        popover.set_parent(widget)

        popover.set_pointing_to(
            Gdk.Rectangle(
                x=int(x),
                y=int(y),
                width=1,
                height=1
            )
        )

        popover.popup()

    def checkbox_callback(self, widget, object_id):

        state = widget.get_active()

        # Save state
        self.object_states[object_id] = state

        if state:
            self.checked_function(object_id)
        else:
            self.unchecked_function(object_id)

    def checked_function(self, object_id):
        print(f"Object {object_id}: Feature enabled")

    def unchecked_function(self, object_id):
        print(f"Object {object_id}: Feature disabled")


app = Testing()
app.run()
