CropShield AI 
1. Project Overview

CropShield AI is a crop disease detection and monitoring system that helps farmers identify possible diseases in their crops using leaf images.
It supports three crops: Rice, Maize, and Wheat. Farmers can upload or capture a leaf image, and the AI model predicts its possible condition along with a confidence score.It also helps farmers track plant health weekly, check previous scan results, receive weather alerts, and ask agricultural questions using voice or text.

2. Key Features

* Disease Detection: Identifies possible crop diseases using leaf images.
* Plant Registration: Allows farmers to register and save individual plants.
* Weekly Monitoring: Captures five photos of the same plant for regular tracking.
* Plant History: Stores previous scan results for comparison.
* Weather Alerts: Provides weather-related updates.
* AI Assistant: Allows farmers to ask questions in English, Tamil, Telugu, Kannada, and Malayalam.
* Uncertain Results: Requests a clearer image or suggests expert review when the prediction is uncertain.

3. Project Workflow
1. Collect leaf image datasets for Rice, Maize, and Wheat.
2. Check the images and remove duplicates or unwanted files.
3. Divide the dataset into training, validation, and testing sets.
4. Train the deep learning model using the prepared images.
5. Test the model and check its performance.
6. Export the trained models into Keras and TensorFlow Lite formats.
7. Connect the models with the CropShield AI application.
8. Allow farmers to upload images and view the results.

4. Setup and Installation

Requirements:

* Python 3
* pip
* Git

Step 1: Clone the repository

git clone <YOUR_GITHUB_REPOSITORY_URL>
cd CropShield-AI

Step 2: Create a virtual environment

For Mac/Linux:

python3 -m venv .venv
source .venv/bin/activate

For Windows:

py -m venv .venv

Step 3: Install the required packages

python -m pip install -r requirements-ml.txt -r requirements-test.txt

Step 4: Add the trained models

Copy the evaluated model files into:

* models/versions/
* models/tensorflow_lite/

Note: Model weights and datasets are maintained separately and are not included in GitHub.

Step 5: Run the tests

python -m pytest -q

Step 6: Start the application

python local_dashboard.py

5. How to Use

1. Open CropShield AI.
2. Register a plant using Talk to CropShield.
3. Capture or upload a clear leaf image.
4. Check the predicted condition and confidence score.
5. Save the result to the registered plant.
6. Use Weekly mode to capture five photos of the same plant.
7. Check previous results in Weekly History.
8. Use the AI assistant to ask agricultural questions through voice or text.

6. Conclusion

CropShield AI helps farmers identify possible crop diseases and monitor plant health regularly. By combining image-based disease detection, weekly tracking, weather alerts, and a multilingual AI assistant, the project aims to make crop monitoring easier and more useful for farmers.
