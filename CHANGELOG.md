# Changes made along with date - 
July 30 - making the Mockup GUI

Forgot to update this for a week straight...

August 7 - Added navigation for the app 

August 8 - Brought the core Stopwatch class from the previous file,added discreet pages for both home and projects(for now), Added some comments, Added the basic functionality of the stopwatch for now.

August 9 - Made a seperate class for each project in the projects page for better handling,brought back the child system, right now it a bit buggy logically but will fix it next time. 

August 10 - Minor bug fix

August 11 - A child is automatically created when a new project is made, button label reflects the current state of children and parent's

August 13 - Added data persistance across different sessions using JSON 
P.S. - Going to work on it only on Thursdays from now on(future me: yeah this rule didn't stick, worked on it whenever I had free time and resources, otherwise this would have taken so much more longer)

August 14 - Updated storage class so that it saves the data wether it be windows or linux

August 16 - Added deletion of projects and tasks and a confirmation window for deletion along with it

August 21 - Decided logo of the app

September 11 - Added CSS to the app 

September 17 - Tested popover in a seperate file

September 20 - Tested right click to call popover

Septweber 24 - Implemented right click to call popover menu rn containing edit and delete button

September 24 - Bug Fix : where the options popup doesn't disappear on its own when clicked on an option and required a seperate click

September 27 - Added the add subtask button in the right click menu

October 3 - Added the button to expand or collapse task's children

October 3 - Added hover color change on both parent and child class

October 3 - Removed rename, delete, and add subtask button from the project row and fully focused on right click menu

October 8 - Added single left click to expand/collapse a row 

October 8 - Added double left click to rename a row

October 8 - If Escape key pressed while editing a name then the former name of the stopwatch is restored

October 16 - Auto save on every minute

October 19 - Added seperate function for settings page creation

October 19 - Added settings option to set auto save interval by user

October 19 - CSS changes

October 19 - Minor CSS changes

October 26 - Tags manager added in settings page

October 26 - Added the deletion option in tags manager

October 26 - Added css to tags manager

October 26 - Added the ability to apply tags to a project

October 26 - Apply tags recursively to all descendants of a tagged project

October 27 - Added seperate function for report page creation

November 1 - Tagged projects can be filtered by tag in reports page

November 1 - Children classes with different tag than the parent's tags' are also displayed now

November 7 - Total time spent on projects containing a tag is displayed

November 7 - Bug fix: excessive CPU load and app unresponsive upon tag selection by user in reports page

November 7 - CSS overhaul

November 17 - Added a seperate stats page function

November 17 - Added basic bar chart rendering for stats page

November 18 - Added scale to the bar chart

Novemeber 19 - Bug fix - Pausing a grand-child was not updating grand-parent and above

November 19 - Code review and commenting/documentation

November 21 - Chart now refreshes every 5 minutes

November 25 - Made some changes for beter windows port

November 25 - Base for home page functionality

November 29 - Better home page

November 29 - Time and button now update in home page too

November 29 - Shortcuts can now be removed from the homepage, switched to a checkBox

November 29 - Updated css for home page, added persistance to homepage content

November 30 - Added a remove button for each shortcut on homepage itself, consistent with the rest of the app

November 30 - Fixed the spacing issue between remove button and name in the home shortcut

November 30 - Deleted projects are auto removed from home page if there

November 30 - Removed some redundant code

December 3 - Improved loading save file functionality