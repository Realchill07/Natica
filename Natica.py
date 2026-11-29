import gi
import time
import uuid
import os
import json
import platform
import sys
from Charts.bar_chart import BarChart

gi.require_version('Adw','1')
gi.require_version('Gtk','4.0')

from gi.repository import Adw,Gtk,GLib,Gdk,Gio

def resource_path(filename):
    if getattr(sys, "frozen", False):
        base = sys._MEIPASS
    else:
        base = os.path.dirname(os.path.abspath(__file__))

    return os.path.join(base, filename)

Adw.init()


#Stopwatch framework and some core functions
class Stopwatch:
    def __init__(self, name, parent=None):
        self.id = str(uuid.uuid4())
        self.name = name
        self.accumulatedSeconds = 0
        self.startTime = None
        self.running = False
        self.children = []
        self.parent = parent
        self.tags = []

    def start(self):
        if self.running:
          return
        self.running = True
        self.startTime = time.time()
        

    def pause(self):
        if not self.running:
          return
        timeAtStop = time.time()
        totalTime = timeAtStop - self.startTime
        self.accumulatedSeconds += totalTime
        self.running = False
        self.startTime = None
        
       
    def get_elapsed(self):
        if self.running:
            return self.accumulatedSeconds + (time.time()-self.startTime)
            
        else:
            return self.accumulatedSeconds
    
    def lap(self):
        for sibling in self.children:
            if sibling.running is True:
                sibling.pause()
        if not self.running:
            self.start()        
        child = Stopwatch("lap",self)
        self.children.append(child)
        child.start()
        return child
    
    def resume(self):
        daddy = self.parent
        if daddy.running:
            for baby in daddy.children:
                if baby.running:
                    baby.pause()
        else:
            daddy.start()
        self.start()
        
    #formatting the data in order to be saved in the json file
    def to_dict(self):
      return {
        "id": self.id,
        "name": self.name,
        "accumulatedSeconds": self.accumulatedSeconds,
        "startTime": self.startTime,
        "running": self.running,
        "tags":self.tags,
        "children": [child.to_dict() for child in self.children]
    }  
      
    @classmethod
    
    #reading from the saved data from the json file in a specific format fitting our system design
    def from_dict(cls, data, parent = None):
      stopwatch = cls(
        data['name'], parent
      )
      stopwatch.id = data['id']
      stopwatch.accumulatedSeconds = data['accumulatedSeconds']
      stopwatch.startTime = data['startTime']
      stopwatch.running = data['running']
      stopwatch.tags = data.get("tags",[])
      
      for child_data in data["children"]:
        child = cls.from_dict(child_data, stopwatch)
        stopwatch.children.append(child)
      
      return stopwatch
    
    @property
    
    #applies the parent's tags on the children recursively
    def all_tags(self):
      inherited = self.parent.all_tags if self.parent else []
      return list(dict.fromkeys(inherited + self.tags))
           
def timeformat(total_seconds):
    total_seconds = int(total_seconds)
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    seconds = total_seconds % 60
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"

class MyApp(Adw.Application):
  def __init__(self):
    super().__init__(application_id = 'io.github.realchill07.Natica')
    self.projects = []
    self.tags = []
    self.project_label = {}
    self.project_buttons = {}
    self.project_widgets = {}
    self.home_projects = {}
    self.home_project_ids = []
    self.storage = Storage()
    self.projects, self.tags_list = self.storage.load()
    self.home_project_ids = self.storage.home_project_ids
    self.auto_save_timer_id = None
    self.auto_save_interval = 5
    
  def on_close_request(self, window):
    self.quit()
    return False
  
  #stuff that will happen on the app start with no user input
  def do_activate(self):
    self.window = Adw.ApplicationWindow(application = self)
    self.window.set_title('Natica')
    self.window.connect("close-request", self.on_close_request)
    self.window.maximize()
    
    header=Adw.HeaderBar()
    title = Gtk.Label(label='Natica')
    title.add_css_class('window-title')
    header.set_title_widget(title)
    
    main_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)

    self.stack = Gtk.Stack()
    
    # making the sidebar
    sidebar = Gtk.ListBox()
    sidebar.set_selection_mode(Gtk.SelectionMode.SINGLE)
    sidebar.add_css_class('navigation-sidebar')
    sidebar.set_size_request(220,-1)
    sidebar.set_margin_top(10)
    sidebar.set_margin_bottom(10)
    sidebar.set_margin_start(10)
    sidebar.set_margin_end(10)
     
    self.stack.add_named(self.create_home_page(),'home')
    self.stack.add_named(self.create_projects_page(),'projects')
    self.stack.add_named(self.create_report_page(), "report")
    self.stack.add_named(self.create_stats_page(), "stats")
    self.stack.add_named(self.create_settings_page(), "settings")
    
    
    self.pages = [
      ("🏠 Home",'home'),
    # This is for sidebar i.e. ("this is displayed in sidebar","kind of an id")
      ("📁 Projects",'projects'),
      ('📊 Report','report'),
      ('📈 Statistics','stats'),
      ("⚙ Settings", "settings")
    ]
    
    for title, page_name in self.pages:
      row = Gtk.ListBoxRow()
            
      row.add_css_class("sidebar-content")
      
      label = Gtk.Label(label=title)
      label.set_halign(Gtk.Align.START)
      
      row.set_child(label)
      
      sidebar.append(row)
      
      
    
    sidebar.select_row(sidebar.get_row_at_index(0))  
      
    sidebar.connect("row-selected",self.change_page)
    
    
    # setting up the layout
    # this is dependent on order so if i put main_box.apped(self.stack) and 
    # then main_box.append(sidebar) then the sidebar will on right
    main_box.append(sidebar)
    main_box.append(self.stack)
    
    self.stack.set_hexpand(True)
    self.stack.set_vexpand(True)
    
    toolbar = Adw.ToolbarView()
    toolbar.add_top_bar(header)
    toolbar.set_content(main_box)
    
    #importing the css file 
    provider = Gtk.CssProvider()

    css_path = resource_path("main.css")
    
    provider.load_from_path(css_path)

    Gtk.StyleContext.add_provider_for_display(
    Gdk.Display.get_default(),
    provider,
    Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
    )
    
    self.window.set_content(toolbar)
    self.window.present()
    
    self.timer_id = GLib.timeout_add(1000, self.on_tick)
    
  def create_home_page(self):
    page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing = 10)
                
    page.set_margin_top(20)
    page.set_margin_bottom(20)
    page.set_margin_start(20)
    page.set_margin_end(20)
                
    label = Gtk.Label(label='Home')
    label.add_css_class('page-titles')
    page.append(label)
    
    self.home_content = Gtk.FlowBox(orientation = Gtk.Orientation.HORIZONTAL)

    page.append(self.home_content)
    return page
  
  def create_settings_page(self):
    page = Gtk.Box(orientation = Gtk.Orientation.VERTICAL, spacing = 10)
    
    page.set_margin_top(20)
    page.set_margin_bottom(20)
    page.set_margin_start(20)
    page.set_margin_end(20)

    label = Gtk.Label(label = 'Settings')
    label.add_css_class('page-titles') 
    page.append(label)  
    
    main_save_box = Gtk.Box(orientation = Gtk.Orientation.VERTICAL, spacing = 10)
    auto_save_row = Gtk.Box(orientation = Gtk.Orientation.HORIZONTAL, spacing = 12)
    main_save_box.add_css_class('box-shadow')
    main_save_box.append(auto_save_row)
    main_tag_row = Gtk.Box(orientation = Gtk.Orientation.HORIZONTAL, spacing = 12)
    
    print(self.auto_save_interval)
    
    auto_save_label = Gtk.Label(label = "Auto save interval (in minutes)")
    auto_save_label.add_css_class('default-text')
    auto_save_label.set_hexpand(True)
    auto_save_label.set_halign(Gtk.Align.START)
    auto_save_row.append(auto_save_label)
    
    #the below line is needed for the spinButton, it tells it what and how to do
    adj = Gtk.Adjustment(value = self.auto_save_interval, lower = 1, upper = 60, step_increment = 1, page_increment = 5, page_size = 0)
    
    self.auto_save_timer_value = Gtk.SpinButton(adjustment = adj, climb_rate = 1, digits = 0)
    self.auto_save_timer_value.connect("value-changed", self.auto_save_updated)
    self.auto_save_timer_value.set_size_request(150,30)
    self.auto_save_timer_value.set_halign(Gtk.Align.END)
    auto_save_row.append(self.auto_save_timer_value)

    focus_controller = Gtk.EventControllerFocus()
    focus_controller.connect("leave", self.auto_save_committed)
    self.auto_save_timer_value.add_controller(focus_controller)   
    
    self.auto_save_status = Gtk.Label(label = "Changes are saved automatically")
    self.auto_save_status.add_css_class('default-text')   
    main_save_box.append(self.auto_save_status)
    
    #automatically creates a scrollable window if the content exceeds the predefined height
    scroll_window = Gtk.ScrolledWindow()
    scroll_window.set_policy(
      Gtk.PolicyType.NEVER,
      Gtk.PolicyType.AUTOMATIC
    )
    scroll_window.set_min_content_height(150)
    
    main_tag_box = Gtk.Box(orientation = Gtk.Orientation.VERTICAL, spacing = 10)
    main_tag_box.add_css_class('box-shadow')

    tag_head_title = Gtk.Label(label='Tags')
    tag_head_title.add_css_class('default-text')
    tag_head_title.set_hexpand(True)
    tag_head_title.set_halign(Gtk.Align.START)
    main_tag_row.append(tag_head_title)
    
    add_tag_button = Gtk.Button(label='Add a Tag')
    add_tag_button.connect("clicked", self.add_tag)
    add_tag_button.set_hexpand(True)
    add_tag_button.set_halign(Gtk.Align.END)
    main_tag_row.append(add_tag_button)
    
    main_tag_box.append(main_tag_row)
    
    self.tags_manage = Gtk.Box(orientation = Gtk.Orientation.VERTICAL,spacing = 10)
    self.tags_manage.add_css_class('tag-manage')
    scroll_window.set_child(self.tags_manage)
    
    main_tag_box.append(scroll_window)
    
    self.refresh_tags()
    
    page.append(main_save_box)
    page.append(main_tag_box)
    
    self.auto_save_timer_value.connect("activate",self.auto_save_committed)
    self.auto_save_updated(self.auto_save_timer_value)
    
    return page
  
  def create_report_page(self):
    self.reports_page = Gtk.Box(orientation = Gtk.Orientation.VERTICAL, spacing = 10)
    
    self.reports_page.set_margin_top(20)
    self.reports_page.set_margin_bottom(20)
    self.reports_page.set_margin_start(20)
    self.reports_page.set_margin_end(20)
    
    label = Gtk.Label(label='Report')
    label.add_css_class('page-titles')
    self.reports_page.append(label)
    
    #string list is like the name suggests it create a list of strings that are passed to it
    tags = Gtk.StringList()
    for tag in self.tags_list:
      tags.append(tag["name"])
    
    #that stringList is then passed to this dropdown, and upon selection of an option it then calls on_tag_selected with the selected option  
    dropdown = Gtk.DropDown(model = tags)
    dropdown.connect("notify::selected-item", self.on_tag_selected)
    
    self.reports_page.append(dropdown)

    self.show_box = Gtk.Box(orientation = Gtk.Orientation.VERTICAL, spacing = 10)
    
    self.ind_boxes_container = Gtk.Box(orientation = Gtk.Orientation.VERTICAL, spacing = 10)
    self.ind_boxes_container.add_css_class("ind-tag-group")
    
    self.show_box.append(self.ind_boxes_container)  
    
    #by default it selects the first tag in the list
    dropdown.set_selected(0)
    self.on_tag_selected(dropdown, None)            
    
    self.reports_page.append(self.show_box)
    
    return self.reports_page

  def create_stats_page(self):
    
    page = Gtk.Box(orientation = Gtk.Orientation.VERTICAL, spacing = 10)

    page.set_margin_top(20)
    page.set_margin_bottom(20)
    page.set_margin_start(20)
    page.set_margin_end(20)

    label = Gtk.Label(label='Statistics')
    label.add_css_class('page-titles')
    page.append(label)   
    
    secondary_page = Gtk.Box(orientation = Gtk.Orientation.HORIZONTAL, spacing = 10)
    page.append(secondary_page)
    
    blah = Gtk.Label(label = "Time spent on each project")
    blah.add_css_class("default-text")
    
    secondary_page.append(blah)
    
    blah2 = Gtk.Label(label = "(Refreshes every 5 minutes)")
    secondary_page.append(blah2)
    
    self.chart = BarChart()
    page.append(self.chart)

    self.update_chart()
    
    self.chart_updating = GLib.timeout_add_seconds(300, self.update_chart)
    
    #from the imported BarChart class object chart is created and then the data is passed to the update_data, 
    #right now it is on app start only, but maybe later it will also maybe connected to a timer like auto_save
    #the chart object also subsequently stores the chart that is returned to it by update_data 
    
    
    return page
  
  def create_projects_page(self):
    page = Gtk.Box(orientation = Gtk.Orientation.VERTICAL, spacing = 10)
    
    page.set_margin_top(20)
    page.set_margin_bottom(20)
    page.set_margin_start(20)
    page.set_margin_end(20)
    
    label = Gtk.Label(label='Projects')
    label.add_css_class('page-titles')
    page.append(label)
    
    button = Gtk.Button(label='+ New Project')
    button.add_css_class('new-project')
    button.connect("clicked", self.on_click_new_project)
    self.pointer_on_hover(button)
    page.append(button)
    
    self.projects_list = Gtk.Box(orientation = Gtk.Orientation.VERTICAL, spacing = 8)
    
    #Same as above, it will auto create a scrollable window/box if needed
    scroll = Gtk.ScrolledWindow()
    scroll.set_hexpand(True)
    scroll.set_vexpand(True)
    scroll.set_child(self.projects_list)
    page.append(scroll)
    
    for stopwatch in self.projects:
      project_widget = self.create_project_only_for_ui(stopwatch)
      self.projects_list.append(project_widget)
    
    return page
  
  #create the proejct and its children list in the projects page recursively  
  def create_project_only_for_ui(self, stopwatch):
    project = project_row(stopwatch)
    self.project_widgets[stopwatch.id] = project
    project.app = self
    
    if stopwatch.id in self.home_project_ids:
      self.add_to_home(stopwatch)
    
    if stopwatch.parent == None:
      project.add_css_class("parent-row")
    else:
      project.add_css_class("child-row")
      
    project.THE_button.connect("clicked",self.on_start_clicked, stopwatch)
    
    project.name_entry.connect("activate", self.edit_project_name, stopwatch, project)
    
    project.expand_collapse_button.connect("clicked", self.expand_collapse, project)
    
    self.project_buttons[stopwatch.id] = project.THE_button
    self.project_label[stopwatch.id] = project.time_label
    
    for child in stopwatch.children:
      child_widget = self.create_project_only_for_ui(child)
      project.children_box.append(child_widget)
    
    return project
    
  #Create the object from class Stopwatch
  def on_click_new_project(self, button):
    stopwatch = Stopwatch("New Project")
    self.projects.append(stopwatch)
    print(stopwatch)
    
    project_widget = self.create_project_only_for_ui(stopwatch)
    self.projects_list.append(project_widget)
    
    self.on_add_child(None, stopwatch, project_widget)
    
    self.storage.save(self.projects, self.tags_list, self.home_project_ids)  
  
  #Decides which function runs for when THE_button is clicked
  def on_start_clicked(self, button, stopwatch):
    if stopwatch.running:
      self.pause_stopwatch(stopwatch)
    else : 
      self.start_stopwatch(stopwatch)
  
  #Switches the pages when we click on them through the sidebar     
  def change_page(self, listbox, row):
    if row is None:
      return
    self.stack.set_visible_child_name(self.pages[row.get_index()][1])
  
  #Updates time lapsed for each project
  def update_stopwatch_label(self, stopwatch):
    elapsed = stopwatch.get_elapsed()

    label = self.project_label[stopwatch.id]
    label.set_label(timeformat(elapsed))
    
    if stopwatch.id in self.home_projects:
      self.home_projects[stopwatch.id]['time'].set_label(timeformat(elapsed))

    for child in stopwatch.children:
      self.update_stopwatch_label(child)
  
  #Helper function      
  def update_labels(self):
    for stopwatch in self.projects:
        self.update_stopwatch_label(stopwatch)
      

  #Helper function for the forementioned helper function
  def on_tick(self):
    self.update_labels()
    return True
  
  #Creates an object of the class stopwatch but this time as a child for an exisiting stopwatch
  def on_add_child(self, button, parent, parent_widget):
    child = Stopwatch('New Task', parent)
    
    parent_widget.expand_collapse_button.set_visible(True)
    
    parent_widget.children_box.set_visible(True) 
    
    self.expand_on_add_child(parent_widget)
    
    parent.children.append(child)
    
    child_widget = self.create_project_only_for_ui(child)
    
    parent_widget.children_box.append(child_widget)  
  
    self.storage.save(self.projects, self.tags_list, self.home_project_ids)  
    
  #Changes the label of THE_button 
  def update_button_label(self, stopwatch):
    button = self.project_buttons[stopwatch.id]
    
    if stopwatch.running:
      button.set_label("Pause")
    else:
      button.set_label("Resume")
      
    if stopwatch.id in self.home_projects:
      home_button = self.home_projects[stopwatch.id]['button']
      
      if stopwatch.running:
        home_button.set_label("Pause")
      else:
        home_button.set_label("Resume")

  #The function which handles when a subtask or a task is resumed or started
  def start_stopwatch(self, stopwatch):
    parent = stopwatch.parent
    
    if parent is not None:
      for sibling in parent.children:
        if sibling is not stopwatch and sibling.running:
          sibling.pause()
          self.update_button_label(sibling)
          self.project_widgets[sibling.id].update_active_state()
    
    while parent is not None:
      if not parent.running:
        parent.start()
        
      self.project_widgets[parent.id].update_active_state()
      self.update_button_label(parent)
      parent = parent.parent
    
    stopwatch.start()
    self.project_widgets[stopwatch.id].update_active_state()
    self.update_button_label(stopwatch) 
  
  #The function which handles when a subtask or a task is paused
  def pause_stopwatch(self, stopwatch):
    parent = stopwatch.parent

    stopwatch.pause()
    self.update_button_label(stopwatch)
    self.project_widgets[stopwatch.id].update_active_state()

    for child in stopwatch.children:
      if child.running:
        self.pause_stopwatch(child)
    
    while parent is not None:
      if parent.running:
        parent.pause()
        
      self.project_widgets[parent.id].update_active_state()
      self.update_button_label(parent)
      parent = parent.parent

    if parent is not None:
      any_child_running = any(child.running for child in parent.children)

      if not any_child_running:
        parent.pause()
        self.update_button_label(parent)
        self.project_widgets[parent.id].update_active_state()
  
  #Function to edit a task or subtask's name
  def edit_project_name(self, button, stopwatch, project):
    if not project.editing:
      project.editing = True
          
      #Stores the original name incase user cancels editing the name
      project.original_name = stopwatch.name
      
      project.name_entry.set_text(stopwatch.name)
      project.name_entry.select_region(0,-1)
      project.name_stack.set_visible_child_name("entry")
      
      project.name_entry.grab_focus()
      
    else:
      new_name = project.name_entry.get_text().strip()
      
      if new_name:
        stopwatch.name = new_name
        project.name_label.set_label(stopwatch.name)
        
      project.name_stack.set_visible_child_name("label")
      project.editing = False   
    
    self.storage.save(self.projects, self.tags_list, self.home_project_ids)  
    
    
  # Function which activates when the window is closed, so that next time the app is opened and data is loaded the task timer doesnt include the period when the app was closed
  def interrupt_stopwatch(self, stopwatch):
    if stopwatch.running:
      stopwatch.pause()
    for child in stopwatch.children:
      self.interrupt_stopwatch(child)
  
  #Helper function for interrup_stopwatch
  def interrupt_running_timers(self):
    for project in self.projects:
      self.interrupt_stopwatch(project)
   
  #calls the helper function and saves the data in a save file
  def prepare_for_close(self):
    self.interrupt_running_timers()
    self.storage.save(self.projects, self.tags_list, self.home_project_ids)  

  #Calls for the above function and then lets the application based on Adw(Libadwaita) do its normal shutdown procedure 
  def do_shutdown(self):
    GLib.source_remove(self.timer_id)
    self.prepare_for_close()
    Adw.Application.do_shutdown(self)
  
  #shows a dialog box for confirmation on deletion of the project and then calls delete_on_response with the response of the user
  def on_delete_clicked(self, button, stopwatch, widget):
    
    dialog = Adw.AlertDialog.new("Delete Project?", f'Delete  "{stopwatch.name}"?')
    
    dialog.add_response("cancel", "Cancel")
    dialog.add_response("delete", "Delete")
    self.pointer_on_hover(dialog)
    
    dialog.set_response_appearance("delete", Adw.ResponseAppearance.DESTRUCTIVE)
    
    dialog.set_default_response("cancel")
    dialog.set_close_response("cancel")
    
    dialog.connect("response", self.delete_on_response, stopwatch, widget)
    dialog.present(self.window)
  
  #sees the response and decide wether to return simply or delete the project and all its children  
  def delete_on_response(self, dialog, response, stopwatch, widget):
    if response != "delete":
      return
    
    if stopwatch.parent is None:
      self.projects.remove(stopwatch)
    else:
      parent = stopwatch.parent
      stopwatch.parent.children.remove(stopwatch)
      
      if not parent.children:
        parent_widget = self.project_widgets[parent.id]
        self.collapse_on_delete_child(parent_widget)
        
    if stopwatch.id in self.home_projects:
      self.remove_from_home(None, stopwatch)
        
      
    widget.unparent()
    self.storage.save(self.projects, self.tags_list, self.home_project_ids)  
    
  #changes the cursor to a pointer if it is hovering over a clickable object
  def pointer_on_hover(self, widget):
    controller = Gtk.EventControllerMotion.new()
        
    def on_enter(*args):
      cursor = Gdk.Cursor.new_from_name("pointer")
      widget.set_cursor(cursor)
              
    def on_exit(*args):
      widget.set_cursor(None)
              
    controller.connect("enter",on_enter)
    controller.connect("leave", on_exit)
    widget.add_controller(controller)
    
  #Function to update and set children visible or not, it also updates the button's text depending on wether the children are visible or not
  def expand_collapse(self,button,project):
    if project.collapsed is True:
      project.children_box.set_visible(True)
      project.collapsed = False
      project.expand_collapse_button.set_label('-')

    elif project.collapsed is not True:
      project.children_box.set_visible(False)
      project.collapsed = True
      project.expand_collapse_button.set_label('+') 
    
  #expands the children_box when a new child is added to an otherwise childless parent  
  def expand_on_add_child(self, project):
    project.children_box.set_visible(True)
    project.collapsed = False
    project.expand_collapse_button.set_label('-')
  
  #collapsed the children_box when the last child is killed
  def collapse_on_delete_child(self, project):
    project.children_box.set_visible(False)
    project.collapsed = True
    project.expand_collapse_button.set_visible(False)
    
  #It is called every user defined minutes to save the state of timers
  def auto_save(self):
    self.storage.save(self.projects, self.tags_list, self.home_project_ids)  
    return True
  
  #updates values whenever the auto_save value is changed
  def auto_save_updated(self, spin_button):
    self.auto_save_interval = spin_button.get_value_as_int()
    
    if self.auto_save_timer_id is not None:
      GLib.source_remove(self.auto_save_timer_id)
      
    self.auto_save_timer_id = GLib.timeout_add_seconds(self.auto_save_interval * 60, self.auto_save)
    
    #this set_text makes the message dynamic
    self.auto_save_status.set_text(f"Auto-save interval : {self.auto_save_interval} minute(s)")
  
  #this is called by the settings page initially when the page is created and when the value is set although it is redundant in the second case 
  def auto_save_committed(self, widget):  
    self.auto_save_status.set_text(f"Auto-save interval : {self.auto_save_interval} minute(s)")
  
  #takes the input for a new tag and adds it to tags_manage box  
  def add_tag(self, button):
    self.tag_name_entry = Gtk.Entry()
    self.tag_name_entry.set_placeholder_text("Enter tag name")
    
    self.tag_name_entry.connect('activate',self.tag_for_ui)
    
    self.tags_manage.append(self.tag_name_entry)
    self.tag_name_entry.grab_focus()
      
    
  def tag_for_ui(self,entry):
    name = entry.get_text()
    
    if not name:
      return 
    
    #casefold - lowercases the entry; and then it is compared to all the stored tags to see if there is any match and if there is a new tag is not added
    if any(tag["name"].casefold() == name.casefold() for tag in self.tags_list):  
      entry.set_text("")
      return
    
    tag = {
      "id" : str(uuid.uuid4()),
      "name" : name 
    }
    
    #tag is added to the list and the text entry is removed from ui and also the ui is updated to include the newly added tag using refresh_tags
    self.tags_list.append(tag)
    
    self.tags_manage.remove(entry)
    
    self.refresh_tags()

    self.storage.save(self.projects, self.tags_list, self.home_project_ids)  

  #used to delete tags from everywhere in the app
  def delete_tag(self, button, tag_id):
    self.tags_list = [
        tag for tag in self.tags_list
        if tag["id"] != tag_id
      ]
    
    #finds any project with the tag and removes it from there and its children recursively
    def remove_tag_from_projects(stopwatch):
      if tag_id in stopwatch.tags:
        stopwatch.tags.remove(tag_id)
      for child in stopwatch.children:
        remove_tag_from_projects(child)
        
    for project in self.projects:
      remove_tag_from_projects(project)
    
    #the new tag state is saved and the deleted tag is removed from ui using refresh_tags    
    self.storage.save(self.projects, self.tags_list, self.home_project_ids)  
    self.refresh_tags()    
  
  #builds the ui containing all the tags 
  def refresh_tags(self):
    child = self.tags_manage.get_first_child()
    
    while child is not None:
      next_child = child.get_next_sibling()
      self.tags_manage.remove(child)
      child = next_child
      
    for tag in self.tags_list:
      ind_tag_row = Gtk.Box(orientation = Gtk.Orientation.HORIZONTAL, spacing = 10)
      
      label = Gtk.Label(label = tag["name"])  
      label.add_css_class('tag-name')
      label.set_halign(Gtk.Align.START)
      label.set_hexpand(True)
      ind_tag_row.append(label)
      
      delete_button = Gtk.Button(label = 'Delete')    
      delete_button.connect('clicked', self.delete_tag, tag["id"])
      ind_tag_row.append(delete_button)
      
      self.tags_manage.append(ind_tag_row)
  
  #visible when right clicking on a project in the projects page; gives options to add a tag or remove a tag from that particular project and its children recursively   
  def add_tag_to_project(self, button, stopwatch, widget): 
    dialog = Adw.Dialog()
    
    content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=10)
    content.set_size_request(300,250)

    content.set_margin_top(20)
    content.set_margin_bottom(20)
    content.set_margin_start(20)
    content.set_margin_end(20)
        
    title = Gtk.Label(label = 'Manage Tags')
    title.add_css_class('default-text')
    content.append(title)
    
    #this is also a auto scrollable window depending on the amount of content
    scroll = Gtk.ScrolledWindow()
    scroll.set_min_content_height(200)
    scroll.set_vexpand(True)
    
    tag_box = Gtk.Box(orientation = Gtk.Orientation.VERTICAL, spacing = 8)
    
    scroll.set_child(tag_box)
    content.append(scroll)
    
    checkboxes = []
    inherited_tags = set(stopwatch.parent.all_tags) if stopwatch.parent else []
    
    #makes all the tags with their respective checkboxes and also filling those checkboxes or not depending if the project already has it 
    for tag in self.tags_list:
      checkbox = Gtk.CheckButton(label = tag["name"])
      checkbox.add_css_class('tag-name')
      
      is_inherited = tag["id"] in inherited_tags
      is_own = tag["id"] in stopwatch.tags
      
      checkbox.set_active(is_inherited or is_own)
      
      #if a checkbox is inherited the option to remove it from the child is removed 
      if is_inherited:
        checkbox.set_sensitive(False)
        
      tag_box.append(checkbox)
      checkboxes.append((tag,checkbox))
      
    button_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL,spacing=10)
    
    save_button = Gtk.Button(label="Save")
    save_button.set_hexpand(True)
    close_button = Gtk.Button(label="Close")
    close_button.set_hexpand(True)
    button_box.append(save_button)
    button_box.append(close_button)
    
    close_button.connect('clicked', lambda f: dialog.close())
    
    #applies the checked tags in that project's tags section but it doesnt store the inherited tags in the children's tags section
    def apply_tags(button):
      selected_tags = [
        tag["id"]
        for tag, checkbox in checkboxes
        if checkbox.get_active()
        and tag["id"] not in inherited_tags
      ]
      
      stopwatch.tags = selected_tags

      self.storage.save(self.projects, self.tags_list, self.home_project_ids)  
      dialog.close()
      
    save_button.connect('clicked',apply_tags)
    content.append(button_box)
      
    dialog.set_child(content)
    
    dialog.present(self.window)  
  
  #makes the dropdown containing all the tags in the reports page
  def on_tag_selected(self, dropdown, param):
    
    # Clear previous report
    while child := self.show_box.get_first_child():
        self.show_box.remove(child)
    
    self.ind_boxes_container = Gtk.Box(orientation = Gtk.Orientation.VERTICAL, spacing = 10)
    self.ind_boxes_container.add_css_class("ind-tag-group")
    
    self.show_box.append(self.ind_boxes_container)

    selected = dropdown.get_selected_item()
    
    self.total = 0

    if not selected:
        return

    selected_tag_name = selected.get_string()

    selected_tag = next(
        (tag for tag in self.tags_list
         if tag["name"] == selected_tag_name),
        None
    )

    if not selected_tag:
        return

    #makes all the projects containing that tag in their own individual boxes with their name and their time
    def add_report_row(project):
        ind_box = Gtk.Box(
            orientation=Gtk.Orientation.HORIZONTAL,
            spacing=10
        )
        
        ind_box.add_css_class("ind-tag")

        label_name = Gtk.Label(label=project.name)
        label_name.set_hexpand(True)
        label_name.add_css_class("report-text")
        label_name.set_halign(Gtk.Align.START)

        time_info = timeformat(project.get_elapsed())
        
        self.total += project.get_elapsed()

        label_time = Gtk.Label(label=time_info)
        label_time.add_css_class("report-text")
        label_time.set_hexpand(True)
        label_time.set_halign(Gtk.Align.END)

        ind_box.append(label_name)
        ind_box.append(label_time)
        
        self.ind_boxes_container.append(ind_box)

        
    #Helper function
    def display(project):

        # Check directly assigned tags, not inherited tags
        if selected_tag["id"] in project.tags:

            add_report_row(project)

            # Don't display descendants separately
            return

        # Search deeper if this project doesn't match
        for child in project.children:
            display(child)

    for project in self.projects:
        display(project)      
    
    #displays the total time clocked for all the projects' containing that tag   
    total_formatted =  timeformat(self.total)
    total_sen = f"Total time spent on this tag - {total_formatted}"
    total_time_tag = Gtk.Label(label = total_sen)
    total_time_tag.add_css_class("box-shadow")
    total_time_tag.add_css_class("default-text")
    self.show_box.append(total_time_tag)
    
  def update_chart(self):    
    #a dict called data is created and inserted with project name and hours spent on it resp.
    self.data = {}
    
    for stopwatch in self.projects:
      self.data[stopwatch.name] = stopwatch.accumulatedSeconds/3600
      
    self.chart.update_data(self.data)
    return True
  
  def add_to_home(self, stopwatch):    
    
    ind_home_view = Gtk.Box(orientation = Gtk.Orientation.VERTICAL, spacing = 20)
    ind_home_view.set_size_request(330,240) 
    ind_home_view.add_css_class('box-shadow')
    
    name_row = Gtk.Overlay()
    
    if stopwatch.parent:
      parent = stopwatch.parent.name
      project_name = Gtk.Label(label = stopwatch.name + "({})".format(parent))
    
    else:
      project_name = Gtk.Label(label = stopwatch.name)
    
    project_name.set_halign(Gtk.Align.CENTER)
    project_name.set_hexpand(True)
    project_name.add_css_class('home-text')
    
    remove_button = Gtk.Button(label = 'X')
    remove_button.connect('clicked', self.remove_from_home, stopwatch)
    remove_button.set_has_frame(False)
    remove_button.set_halign(Gtk.Align.END)
    remove_button.set_hexpand(False)
    
    project_time = Gtk.Label(label = timeformat(stopwatch.get_elapsed()))
    project_time.add_css_class('default-text')
    project_time.add_css_class('home-time')
    
    the_button = Gtk.Button(label = 'Start')
    the_button.connect('clicked',self.on_start_clicked, stopwatch)
    the_button.add_css_class('default-button')
    the_button.set_halign(Gtk.Align.CENTER)
    the_button.set_hexpand(True)
    the_button.add_css_class('home-text')
    
    name_row.set_child(project_name)
    name_row.add_overlay(remove_button)
    ind_home_view.append(name_row)
    ind_home_view.append(project_time)
    ind_home_view.append(the_button)
    
    self.home_content.append(ind_home_view)
    
    self.home_projects[stopwatch.id] = {
      'time' : project_time,
      'button' : the_button,
      'container' : ind_home_view
    }
    
  def remove_from_home(self, button, stopwatch):
    if stopwatch.id not in self.home_projects:
        return

    container = self.home_projects[stopwatch.id]['container']

    self.home_content.remove(container)

    del self.home_projects[stopwatch.id]
    
    self.home_project_ids.remove(stopwatch.id)
    
    self.storage.save(self.projects, self.tags_list, self.home_project_ids)
    
  def checkbox_status(self, widget,stopwatch):
    if stopwatch.id in self.home_project_ids:
      widget.set_active(False)
      return
    if widget.get_active():
      self.add_to_home(stopwatch)
      if stopwatch.id not in self.home_project_ids:
        self.home_project_ids.append(stopwatch.id)
    else:
      self.remove_from_home(stopwatch, widget)
      if stopwatch.id in self.home_project_ids:
        self.home_project_ids.remove(stopwatch.id)

    self.storage.save(self.projects, self.tags_list, self.home_project_ids)  
    
#If we consider the class Stopwatch to be the framework, this class is like how that framework is showed/displayed in the app
class project_row(Gtk.Box):
  def __init__(self, stopwatch):
    super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing = 10)
    
    self.stopwatch = stopwatch
    self.single_click_timer = None
    
    #row for parents
    self.row = Gtk.Box(orientation = Gtk.Orientation.HORIZONTAL, spacing = 5)
    
    #row for all the non interactive components of a row
    self.content_area = Gtk.Box(orientation = Gtk.Orientation.HORIZONTAL, spacing = 0)

    #Collapse/Expand button for each task and sub-task
    self.expand_collapse_button = Gtk.Button(label = '+')
    self.row.append(self.expand_collapse_button)
    self.pointer_on_hover(self.expand_collapse_button)
    self.collapsed = True 
    
    if(stopwatch.children):
      self.expand_collapse_button.set_visible(True)
    else:
      self.expand_collapse_button.set_visible(False)
   
      
    self.name_stack = Gtk.Stack()
    self.content_area.append(self.name_stack)
      
    #entry for renaming the stopwatch
    self.name_entry = Gtk.Entry()
    self.name_entry.set_text(stopwatch.name)
    
    #Stores the original name incase user cancels editing the name
    
    key_controller = Gtk.EventControllerKey()
    key_controller.connect("key-pressed",self.on_edit_key)
    self.name_entry.add_controller(key_controller)
    
    #Name label for the stopwatch
    self.name_label = Gtk.Label(label = stopwatch.name)
    self.name_label.set_halign(Gtk.Align.START)
    self.name_label.set_hexpand(True)
    
    #kind of how it is decided that what will be visible - the final name or the editable name
    self.name_stack.add_named(self.name_label,"label")
    self.name_stack.add_named(self.name_entry,"entry")
    self.name_stack.set_visible_child_name("label")
    self.name_stack.set_hexpand(True)
    
    #Timer label
    self.time_label = Gtk.Label(label = '00:00:00')
    self.content_area.append(self.time_label)
    
    
    self.row.append(self.content_area)
    
    #Edit Button
    self.editing = False
    
    #Button to resume/start/pause the stopwatch
    self.THE_button = Gtk.Button(label = 'Start')
    self.row.append(self.THE_button)
    self.pointer_on_hover(self.THE_button)
  
    #row for each children... duh
    self.children_box = Gtk.Box(orientation= Gtk.Orientation.VERTICAL, spacing = 7)
    self.children_box.set_margin_start(25)
    
    #calls the on_right_click if the right button is clicked on the mouse, helps in showing the right click menu for a project
    gesture_menu = Gtk.GestureClick()
    gesture_menu.set_button(3)
    gesture_menu.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
    gesture_menu.connect("pressed",self.on_right_click, stopwatch)
    self.row.add_controller(gesture_menu)

    #calls on_left_click if the left button is clicked on the mouse, helps in controlling wether the children of a project are visible or not
    gesture_expand = Gtk.GestureClick()
    gesture_expand.set_button(1)
    gesture_expand. set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
    gesture_expand.connect("pressed",self.on_left_click)
    self.content_area.add_controller(gesture_expand)
    
    self.children_box.set_visible(False)
    
    self.append(self.row)
    self.append(self.children_box)
  
  #it is also here since i couldn't figure out why self.app is not working above on THE_button 🥀 but is working below; same task though
  def pointer_on_hover(self, widget):
    controller = Gtk.EventControllerMotion.new()
        
    def on_enter(*args):
      cursor = Gdk.Cursor.new_from_name("pointer")
      widget.set_cursor(cursor)
              
    def on_exit(*args):
      widget.set_cursor(None)
              
    controller.connect("enter",on_enter)
    controller.connect("leave", on_exit)
    widget.add_controller(controller)
  
     
  #Decides wether to expand/collapse a row's children or rename depending on number of left clicks in a 300ms time period
  def on_left_click(self, gesture, n_press, x, y):
    if self.editing: return
    if n_press == 1:
      self.single_click_timer = GLib.timeout_add(300, self.do_single_click)
    elif n_press == 2:
      if self.single_click_timer:
        GLib.source_remove(self.single_click_timer)
        self.single_click_timer = None
      self.rename_gesture()

  #helper function
  def do_single_click(self):
    self.expand_collapse_gesture()
    self.single_click_timer = None
    return False

  #Function to expand/collapse a row's children box when activated through gesture
  def expand_collapse_gesture(self):
    if self.editing: return
    if self.collapsed is True:
      self.children_box.set_visible(True)
      self.collapsed = False
      self.expand_collapse_button.set_label('-')
        
    elif self.collapsed is not True:
      self.children_box.set_visible(False)
      self.collapsed = True
      self.expand_collapse_button.set_label('+')    
  
  #calls function to edit name 
  def rename_gesture(self):      
    self.app.edit_project_name(None, self.stopwatch, self)
  
  def on_edit_key(self, controller, keyval, keycode, state):
    if keyval == Gdk.KEY_Escape:
      self.name_entry.set_text(self.original_name)
      self.name_stack.set_visible_child_name("label")
      self.editing = False
      self.name_entry.set_position(0)
      
      return True
    
    return False
  
  #since some css is added when a project is active, it adds and removes the active css class on projects and sub-projects 
  def update_active_state(self):
    if self.stopwatch.running:
      self.add_css_class('active-row')
    else:
      self.remove_css_class('active-row')
        
  def on_right_click(self, gesture, n_press, x, y, stopwatch):

    popup = Gtk.Popover()
    popup.set_parent(self.row)

    # Creates menu layout
    menu_box = Gtk.Box(
        orientation=Gtk.Orientation.VERTICAL,
        spacing=0
    )
    
    #closes the menu automatically when a button is clicked 
    def run_then_close(action):
      def handler(_button):
        popup.popdown()
        action(None, stopwatch, self)
      return handler
    
    def run_then_close_for_home(action, stopwatch):
      def handler(button):
        action(button,stopwatch)
        time.sleep(0.2)
        popup.popdown()
      return handler
    
    # Delete button
    delete_button = Gtk.Button(label="Delete")
    delete_button.set_has_frame(False)
    
    #calls delete function through run then close, this will close the popup 
    #before calling the function 
    delete_button.connect("clicked",run_then_close(self.app.on_delete_clicked))
    

    # Edit button
    edit_button = Gtk.Button(label="Edit")
    edit_button.set_has_frame(False)

    #same for the edit button
    edit_button.connect("clicked", run_then_close(self.app.edit_project_name))
    
    #Sub-task button
    add_child_button = Gtk.Button(label='Add Subtask')
    add_child_button.set_has_frame(False)
    
    #calls its main function through run then calls which also call popdown before 
    #calling the intended function
    add_child_button.connect('clicked',run_then_close(self.app.on_add_child))
    
    #Manage tag button
    add_tag = Gtk.Button(label = 'Manage tag')
    add_tag.set_has_frame(False)
    add_tag.connect('clicked', run_then_close(self.app.add_tag_to_project))
    
    #Add to home button
    add_to_home = Gtk.CheckButton(label = 'Add to home')
    
    if len(self.app.home_projects) == 4 and stopwatch.id not in self.app.home_projects:
      add_to_home.set_sensitive(False)
    
    is_added = stopwatch.id in self.app.home_project_ids
    add_to_home.set_active(is_added)
    
    add_to_home.connect('toggled', run_then_close_for_home(self.app.checkbox_status, stopwatch))

    menu_box.append(edit_button)
    menu_box.append(delete_button)
    menu_box.append(add_child_button)
    menu_box.append(add_tag)
    menu_box.append(add_to_home)

    popup.set_child(menu_box)

    #visual of the popup
    rect = Gdk.Rectangle()
    rect.x, rect.y, rect.height, rect.width = int(x), int(y), 1, 1

    popup.set_pointing_to(rect)
    popup.connect("closed", lambda p: p.unparent())

    popup.popup()
    
    
#Class that handles storing the data and some of the functions relevant to it since 2 of the functions related to storage lives in the class Stopwatch
class Storage:
  def __init__(self):
    if platform.system() == "Windows":
      base_directory = os.environ.get(
        "LOCALAPPDATA",
        os.path.expanduser("~")
      )
      self.directory = os.path.join(
        base_directory, "Natica"
      )
    else:
      self.directory = os.path.expanduser("~/.local/share/natica")

    self.file_path = os.path.join(self.directory,"data.json")

    os.makedirs(self.directory,exist_ok=True)
  
  #writes to the save file   
  def save(self, projects, tags_list, home_project_ids):
    data = {
      "projects": [
        project.to_dict()
        for project in projects  
      ],
      "tags": tags_list,
      "home_projects": home_project_ids
    }
    
    with open (self.file_path, "w") as file:
      json.dump(data, file, indent = 2)
  
  #reads from the save file     
  def load(self):
    if not os.path.exists(self.file_path):
      return [],[]
    
    with open (self.file_path, "r") as file:
      data = json.load(file)
      
    projects = []
    
    for project_data in data['projects']:
      project = Stopwatch.from_dict(project_data)
      projects.append(project)
      
    tags_list = data.get("tags",[])
    
    self.home_project_ids = data.get("home_projects", [])
      
    return projects, tags_list
  
  
Natica = MyApp()
Natica.run()
