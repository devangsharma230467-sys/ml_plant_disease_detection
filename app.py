import os
import base64
import requests
from flask import Flask, request, render_template, jsonify
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max-limit

KINDWISE_API_KEY = os.getenv("KINDWISE_API_KEY")

def predict_disease(image_path):
    """
    Calls the Kindwise (Plant.id) API to assess plant health.
    """
    if not KINDWISE_API_KEY:
        return {"success": False, "error": "API Key is missing. Please set KINDWISE_API_KEY."}

    try:
        with open(image_path, 'rb') as file:
            image_base64 = base64.b64encode(file.read()).decode('ascii')
            
        url = 'https://api.plant.id/v3/health_assessment?details=description,treatment'
        headers = {
            'Api-Key': KINDWISE_API_KEY,
            'Content-Type': 'application/json'
        }
        data = {
            'images': [image_base64]
        }

        response = requests.post(url, headers=headers, json=data)
        response.raise_for_status()
        result = response.json()
        
        # Parse result
        is_healthy = result.get("result", {}).get("is_healthy", {})
        health_probability = is_healthy.get("probability", 0)
        
        suggestions = result.get("result", {}).get("disease", {}).get("suggestions", [])
        plant_name = "Plant (from image)"
        
        if suggestions:
            best_suggestion = suggestions[0]
            disease_name = best_suggestion["name"]
            confidence = round(best_suggestion["probability"] * 100, 2)
            
            # Plant.id might return treatment details if requested
            details = best_suggestion.get("details", {})
            treatment_info = details.get("treatment", {})
            
            # treatment_info might be a dict of treatments like biological, chemical, prevention
            # Let's extract a readable string
            if isinstance(treatment_info, dict) and treatment_info:
                treatment = ""
                for k, v in treatment_info.items():
                    treatment += f"**{k.capitalize()}:** {' '.join(v) if isinstance(v, list) else v}\n"
            else:
                treatment = details.get("description", "No specific treatment available.")

            # Only say it's healthy if the API is >90% sure it's healthy AND the top disease is <10% likely
            if health_probability > 0.90 and best_suggestion["probability"] < 0.10:
                 disease_name = "None (Healthy)"
                 treatment = "Your plant appears to be healthy! Keep maintaining proper care."
                 confidence = round(health_probability * 100, 2)
                 
            return {
                "success": True,
                "disease": disease_name,
                "plant": plant_name,
                "treatment": treatment,
                "confidence": confidence
            }
        else:
            # If there are no disease suggestions at all, it's definitely healthy
            return {
                "success": True,
                "disease": "None (Healthy)",
                "plant": plant_name,
                "treatment": "Your plant appears to be healthy! Keep maintaining proper care.",
                "confidence": round(health_probability * 100, 2) if health_probability else 99.0
            }
            
    except requests.exceptions.RequestException as e:
        error_message = str(e)
        if e.response is not None:
             try:
                 error_message = e.response.json()
             except:
                 error_message = e.response.text
        return {"success": False, "error": f"API request failed: {error_message}"}
    except Exception as e:
        return {"success": False, "error": str(e)}

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/predict', methods=['POST'])
def predict():
    try:
        if 'file' not in request.files:
            return jsonify({"success": False, "error": "No file uploaded"})
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({"success": False, "error": "No file selected"})

        if file:
            filename = "temp_upload.jpg"
            
            # Use an absolute path to be 100% safe in production
            base_dir = os.path.abspath(os.path.dirname(__file__))
            upload_folder = os.path.join(base_dir, 'static', 'uploads')
            
            # Ensure the upload directory exists (critical for production with Gunicorn)
            os.makedirs(upload_folder, exist_ok=True)
                
            filepath = os.path.join(upload_folder, filename)
            file.save(filepath)
            
            result = predict_disease(filepath)
            return jsonify(result)
            
    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        return jsonify({"success": False, "error": f"Server crash: {str(e)} | Details: {error_details}"})

if __name__ == '__main__':
    if not os.path.exists(app.config['UPLOAD_FOLDER']):
        os.makedirs(app.config['UPLOAD_FOLDER'])
    app.run(debug=True, port=5000)
