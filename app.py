from flask import Flask, request, jsonify, render_template_string
from config import API_KEY  

app = Flask(__name__)     #Create the application

# ---------------------------
# API Key
# ---------------------------
API_KEY = "API_KEY"
                                               #help to store and protect the API Key endpoints
# ---------------------------
# Conversion functions
# ---------------------------
CONVERSIONS = {
    "miles_to_km": lambda x: x * 1.60934,
    "km_to_miles": lambda x: x / 1.60934,
    "pounds_to_kg": lambda x: x * 0.453592,
    "kg_to_pounds": lambda x: x / 0.453592,
    "c_to_f": lambda x: (x * 9/5) + 32,
    "f_to_c": lambda x: (x - 32) * 5/9
}                                                #conversion function

ALLOWED_UNITS = ["miles", "km", "pounds", "kg", "C", "F"]

# Store last 10 conversions
history = []

# ---------------------------
# Dashboard 
# ---------------------------
DASHBOARD_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>SI Class-Project Unit Converter</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            background: #f4f7f8;
            color: #333;
            text-align: center;
            padding: 20px;
        }
        h1 { color: #2c3e50; }
        form { margin: 20px auto; }
        select, input[type=text], input[type=submit] {
            padding: 8px;
            margin: 5px;
            border-radius: 5px;
            border: 1px solid #ccc;
        }
        input[type=submit] {
            background-color: #3498db;
            color: white;
            cursor: pointer;
        }
        input[type=submit]:hover {
            background-color: #2980b9;
        }
        .reset-btn {
            background-color: #e74c3c;
            color: white;
            padding: 10px 20px;
            margin: 20px auto;
            border: none;
            border-radius: 8px;
            cursor: pointer;
            display: block;
        }
        .reset-btn:hover {
            background-color: #c0392b;
        }
        table {
            margin: 20px auto;
            border-collapse: collapse;
            width: 60%;
            background-color: white;
        }
        th, td {
            border: 1px solid #ccc;
            padding: 8px;
        }
        th {
            background-color: #3498db;
            color: white;
        }
        p.error { color: red; font-weight: bold; }
    </style>
</head>
<body>
    <h1>SI Class-Project Unit Converter</h1>
    <form method="post" action="/">
        Value: <input type="text" name="value" required>
        From Unit: 
        <select name="from_unit">
            {% for u in units %}<option value="{{ u }}">{{ u }}</option>{% endfor %}
        </select>
        To Unit: 
        <select name="to_unit">
            {% for u in units %}<option value="{{ u }}">{{ u }}</option>{% endfor %}
        </select>
        <input type="submit" value="Convert">
    </form>

    <!-- Reset Button -->
    <form method="post" action="/reset">
        <button type="submit" class="reset-btn">Reset History</button>
    </form>

    {% if result is defined %}
        <h2>Result:</h2>
        <p>{{ value }} {{ from_unit }} = {{ result }} {{ to_unit }}</p>
    {% endif %}

    {% if history %}
        <h2>Conversion History (last 10)</h2>
        <table>
            <tr><th>Value</th><th>From Unit</th><th>To Unit</th><th>Result</th></tr>
            {% for item in history %}
            <tr>
                <td>{{ item.value }}</td>
                <td>{{ item.from_unit }}</td>
                <td>{{ item.to_unit }}</td>
                <td>{{ item.result }}</td>
            </tr>
            {% endfor %}
        </table>
    {% endif %}

    {% if error is defined %}
        <p class="error">{{ error }}</p>
    {% endif %}
</body>
</html>
"""

# ---------------------------
# Dashboard route
# ---------------------------
@app.route("/", methods=["GET", "POST"])
def dashboard():
    if request.method == "POST":
        try:
            value = float(request.form["value"])
            from_unit = request.form["from_unit"]
            to_unit = request.form["to_unit"]

            key = f"{from_unit.lower()}_to_{to_unit.lower()}"

            if key not in CONVERSIONS:
                return render_template_string(DASHBOARD_HTML,
                                              units=ALLOWED_UNITS,
                                              error=f"Unsupported conversion: {from_unit} → {to_unit}",
                                              history=history)

            result = round(CONVERSIONS[key](value), 4)

            # Save to history
            history.insert(0, {"value": value, "from_unit": from_unit, "to_unit": to_unit, "result": result})
            if len(history) > 10:
                history.pop()

            return render_template_string(DASHBOARD_HTML,
                                          units=ALLOWED_UNITS,
                                          result=result,
                                          value=value,
                                          from_unit=from_unit,
                                          to_unit=to_unit,
                                          history=history)

        except ValueError:
            return render_template_string(DASHBOARD_HTML,
                                          units=ALLOWED_UNITS,
                                          error="Value must be a number",
                                          history=history)

    return render_template_string(DASHBOARD_HTML, units=ALLOWED_UNITS, history=history)

# ---------------------------
# Reset history
# ---------------------------
@app.route("/reset", methods=["POST"])
def reset_history():
    history.clear()
    return render_template_string(DASHBOARD_HTML, units=ALLOWED_UNITS, history=history, error="History has been reset!")

# ---------------------------
# API: Help
# ---------------------------
@app.route("/api/help", methods=["GET"])
def api_help():
    api_key = request.headers.get("API_KEY")
    if api_key != API_KEY:
        return jsonify({"error": "Invalid API Key"}), 401

    return jsonify({
        "message": "University Unit Converter API",
        "usage": {
            "endpoint": "/api/convert",
            "method": "POST",
            "json_format": {
                "value": "number",
                "from_unit": "km, miles, kg, pounds, C, F",
                "to_unit": "km, miles, kg, pounds, C, F"
            },
            "example": {
                "value": 10,
                "from_unit": "km",
                "to_unit": "miles"
            }
        },
        "allowed_units": ALLOWED_UNITS
    })

# ---------------------------
# API: Convert
# ---------------------------
@app.route("/api/convert", methods=["POST"])
def api_convert():
    api_key = request.headers.get("API_KEY")
    if api_key != API_KEY:
        return jsonify({"error": "Invalid API Key"}), 401

    data = request.get_json()
    if not data:
        return jsonify({"error": "Missing JSON body"}), 400

    required = ["value", "from_unit", "to_unit"]
    for field in required:
        if field not in data:
            return jsonify({"error": f"Missing field: {field}"}), 400

    value = data["value"]
    from_unit = data["from_unit"].lower()
    to_unit = data["to_unit"].lower()

    if not isinstance(value, (int, float)):
        return jsonify({"error": "Value must be a number"}), 400

    key = f"{from_unit}_to_{to_unit}"            #Build conversion key

    if key not in CONVERSIONS:
        return jsonify({"error": f"Unsupported conversion: {from_unit} → {to_unit}"}), 400

    result = round(CONVERSIONS[key](value), 4)

    history.insert(0, {"value": value, "from_unit": from_unit, "to_unit": to_unit, "result": result})
    if len(history) > 10:
        history.pop()

    return jsonify({
        "success": True,
        "input": {"value": value, "from_unit": from_unit, "to_unit": to_unit},
        "result": result
    })

# ---------------------------
# Run Flask app
# ---------------------------
#if __name__ == "__main__":          #allow to run  
    #app.run(debug=True)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
