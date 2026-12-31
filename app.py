import os
from flask import Flask, jsonify, request
from google import genai

app = Flask(__name__)
client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY", ""))
MODEL_ID = "gemini-2.5-flash"


def respuesta_alexa(texto, cerrar=False):
    salida = {
        "version": "1.0",
        "response": {
            "outputSpeech": {
                "type": "PlainText",
                "text": texto,
            },
            "shouldEndSession": cerrar,
        },
    }
    if not cerrar:
        salida["response"]["reprompt"] = {
            "outputSpeech": {
                "type": "PlainText",
                "text": "Dime otra pregunta cuando quieras.",
            }
        }
    return jsonify(salida)


@app.get("/")
def estado():
    return "Viernes activo", 200


@app.post("/alexa")
def alexa():
    data = request.get_json(silent=True) or {}
    req = data.get("request", {})
    tipo = req.get("type")

    if tipo == "LaunchRequest":
        return respuesta_alexa("Viernes está listo. Di dime o pregunta seguido de tu duda.")

    if tipo == "IntentRequest":
        intent = req.get("intent", {})
        nombre = intent.get("name")

        if nombre in ("AMAZON.StopIntent", "AMAZON.CancelIntent"):
            return respuesta_alexa("Listo, hasta luego.", cerrar=True)

        if nombre == "AMAZON.HelpIntent":
            return respuesta_alexa("Puedes decir: dime por qué el cielo es azul.")

        if nombre == "PreguntaIntent":
            slots = intent.get("slots") or {}
            consulta = (slots.get("consulta") or {}).get("value")
            if not consulta:
                return respuesta_alexa("No escuché bien la pregunta. Intenta de nuevo.")

            prompt = (
                "Responde en español claro, natural y breve (máximo 3 oraciones), "
                f"pensado para leerse en voz alta en un altavoz: {consulta}"
            )
            try:
                res = client.models.generate_content(
                    model=MODEL_ID,
                    contents=prompt,
                )
                texto = (res.text or "No obtuve respuesta.").strip()
                return respuesta_alexa(texto)
            except Exception:
                return respuesta_alexa("Hubo un error al consultar Gemini. Intenta otra vez.")

    return respuesta_alexa("No entendí ese comando.")
