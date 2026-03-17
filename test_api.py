import os
import google.generativeai as genai

api_key = os.environ.get("GEMINI_API_KEY")
genai.configure(api_key=api_key)

model = genai.GenerativeModel('gemini-2.5-flash')
try:
    response = model.generate_content("Say hello")
    print("Success: ", response.text)
except Exception as e:
    print("Error: ", str(e))
