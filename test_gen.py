import sys
import os

# Add the project root to sys.path
sys.path.append(os.getcwd())

from backend.generator import generate_pdf

def test_generation():
    input_dir = os.path.abspath("test_data")
    output_path = os.path.abspath("test_output.pdf")
    
    print(f"Testing generation from {input_dir} to {output_path}")
    
    try:
        generate_pdf(input_dir, output_path, lambda p, m: print(f"[{p*100:.0f}%] {m}"))
        if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
            print("SUCCESS: PDF generated.")
        else:
            print("FAILURE: PDF not found or empty.")
    except Exception as e:
        print(f"FAILURE: Exception occurred: {e}")
        # Print stack trace
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_generation()
