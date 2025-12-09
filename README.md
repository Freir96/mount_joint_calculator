
Documentation: The repository must include a README file with clear instructions on:
How to setup and run the application.
How to execute the test suite to verify the results
Public methods must have concise documentation.


## How to run the application

### Command line

python mount_joint_calculator.py -i <input_file> -o <output_file> -d <draw_file>

JSON input format example:

{
    "panels": [
        {
            "x": 0,
            "y": 0  
        }
        ...
    ]
}
Where x and y are the coordinates of the top left corner of the panel.

### Implementation

class Panel requires x and y coordinates of the top left corner of the panel, but can accept optional width and height parameters.

Class MountJointCalculator requires a list of panels and calculates the mounts and joints for the panels. It can also draw the resulting diagram to a png file.

