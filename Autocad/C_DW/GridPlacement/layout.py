from pyautocad import Autocad
import win32com.client
import time

def create_all_layouts():
    try:
        # Initialize AutoCAD
        acad = Autocad()
        print(f"Connected to AutoCAD {acad.doc.Name}")
        
        # Your specific template path
        template_path = r"C:\Users\madupoju.sanjana\Downloads\fdh_dwg.dwg"
        
        # Create a command string
        command_string = f'-LAYOUT Template *\n'
        
        # Send command to AutoCAD
        acad.doc.SendCommand(command_string)
        
        # Wait for command to complete
        time.sleep(1)
        
        print("All layouts created successfully!")
            
    except Exception as e:
        print(f"Error occurred: {str(e)}")

def main():
    print("Starting layout creation process...")
    create_all_layouts()

if __name__ == "__main__":
    main()