Prerequisites
Before starting, ensure the following are installed:
- Python (3.10+): Can be downloaded from python.org.
- Ollama: Required to run the local AI models. Can be downloaded from ollama.com.

Step-by-Step Setup Instructions

1. Extract the Project Files
Unzip the submitted project folder and open a terminal (Command Prompt, PowerShell, or macOS/Linux Terminal) in that directory.

2. Create and Activate a Virtual Environment
It's highly recommended to use a virtual environment to avoid dependency conflicts.

# Create the virtual environment
python -m venv venv

# Activate it (Windows PowerShell):
.\venv\Scripts\Activate.ps1

# Activate it (Windows Command Prompt):
.\venv\Scripts\activate.bat

# Activate it (macOS/Linux):
source venv/bin/activate

3. Install Python Dependencies
With the virtual environment activated, install the required packages:
pip install -r requirements.txt

4. Download the Base AI Model
The project relies on a lightweight local language model (qwen2.5:1.5b). Pull it via Ollama:
ollama pull qwen2.5:1.5b

5. Generate the Custom VC Analyst Agent
The application uses a specifically crafted, fine-tuned personality. Run the following commands to generate the Modelfile and correctly register the AI agent:

# Generate the Modelfile with the custom system prompt and memory
python create_modelfile.py

# Tell Ollama to create the custom model named "vc-analyst"
ollama create vc-analyst -f Modelfile

6. Launch the Application
Finally, start the Streamlit web interface:
streamlit run app.py

The application will automatically open in the default web browser at http://localhost:8501.

How to Test the Project

Once the app is running:
- Use the sidebar to select one of the "Mock Datasets" (e.g., Acme AI, HealthSync) or input custom data manually.
- Click the "Run Due Diligence" button at the bottom of the sidebar.
- The multi-agent workflow will trigger, processing the Github/LinkedIn contexts, giving a deterministic score, and printing out a final written report with an INVEST, WATCH, or PASS recommendation.
- Testing the Learning Loop: Below the FMF score, use the slider to correct the score and click "Submit Feedback".
- Click "Retrain vc-analyst" in the sidebar to inject that feedback directly back into the AI model's future behavior.
