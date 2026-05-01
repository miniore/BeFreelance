from google import genai
import json
import os
import requests
from bs4 import BeautifulSoup

client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))
CONFIG_FILE = "config.json"


def extraer_contenido_url(url):
    """Extrae el texto contenido de una URL"""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        response = requests.get(url, headers=headers, timeout=10)
        soup = BeautifulSoup(response.content, 'html.parser')

        # Eliminar scripts y estilos
        for script in soup(["script", "style"]):
            script.decompose()

        text = soup.get_text()
        # Limpiar espacios en blanco múltiples
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        text = '\n'.join(chunk for chunk in chunks if chunk)

        return text
    except Exception as e:
        print(f"❌ Error leyendo la URL: {e}")
        return None


def cargar_config():
    """Carga la configuración desde config.json"""
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return None


def crear_config_interactivo():
    """Crea un config nuevo preguntando al usuario"""
    print("⚙️  Configuración no encontrada. Vamos a crear tu perfil:\n")

    experiencia = input("¿Años de experiencia? (ej: 3) ")
    tecnologias = input("¿Tecnologías principales? (separadas por coma, ej: C,Python,C#) ")
    fortalezas = input("¿Fortalezas? (separadas por coma, ej: sistemas,concurrencia) ")
    debilidades = input("¿Debilidades? (separadas por coma, ej: web,frameworks) ")
    nivel = input("¿Nivel? (junior/mid/senior) ")

    config = {
        "perfil": {
            "experiencia": experiencia,
            "tecnologias_principales": [t.strip() for t in tecnologias.split(",")],
            "fortalezas": [f.strip() for f in fortalezas.split(",")],
            "debilidades": [d.strip() for d in debilidades.split(",")],
            "nivel": nivel
        },
        "modelo": "gemini-2.5-flash",
        "historial_archivo": "analisis.json"
    }

    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)

    print(f"\n✅ Configuración guardada en {CONFIG_FILE}")
    return config


def cargar_prompt(oferta, perfil):
    """Genera el prompt dinámicamente según el perfil del usuario"""

    # Construimos la descripción del perfil
    perfil_desc = f"""- {perfil['experiencia']} de experiencia
- Tecnologías: {', '.join(perfil['tecnologias_principales'])}
- Fortalezas: {', '.join(perfil['fortalezas'])}
- Debilidades: {', '.join(perfil['debilidades'])}
- Nivel: {perfil['nivel']}"""

    with open("prompt.txt", "r", encoding="utf-8") as f:
        template = f.read()

    # Reemplazamos las variables en el template
    prompt = template.replace("{PERFIL}", perfil_desc)
    prompt = prompt.replace("{OFERTA}", oferta)

    return prompt


def analizar_oferta(oferta, config):
    """Analiza una oferta usando el perfil del config"""
    prompt = cargar_prompt(oferta, config["perfil"])

    response = client.models.generate_content(
        model=config["modelo"],
        contents=prompt,
        config={
            "temperature": 0.3
        }
    )

    contenido = response.text if response.text else ""
    return contenido


def imprimir_resultado(resultado):
    try:
        resultado = resultado.replace("```json", "").replace("```", "")
        print("\nRAW RESPONSE:\n", resultado)
        data = json.loads(resultado)
        print("\n--- RESULTADO ---\n")
        print(f"📊 Dificultad: {data['dificultad']}")
        print(f"🎯 Encaje: {data['encaje']}")
        print(f"💻 Tecnologías: {', '.join(data['tecnologias'])}")
        print(f"❌ Qué falta: {', '.join(data['que_falta'])}")
        print(f"💰 Salario: {data.get('salario', 'no especificado')}")
        print(f"⏱️  Duración: {data.get('duracion', 'no especificado')}")
        print(f"📋 Detalles adicionales: {data.get('detalles_adicionales', 'N/A')}")
        print(f"✅ Recomendación: {data['recomendacion']}")
        print(f"📝 Razón: {data['razon']}")
    except:
        print("\nRespuesta sin parsear:\n")
        print(resultado)


if __name__ == "__main__":
    # Cargar o crear configuración
    config = cargar_config()
    if not config:
        config = crear_config_interactivo()

    print(f"\n👤 Perfil: {config['perfil']['nivel']} - {config['perfil']['experiencia']}")
    print(f"💻 Tech: {', '.join(config['perfil']['tecnologias_principales'])}\n")

    print("¿Cómo quieres ingresar la oferta?")
    print("1. Pegar el texto")
    print("2. Ingresar URL")

    opcion = input("\nSelecciona una opción (1/2): ").strip()

    oferta = ""
    if opcion == "1":
        print("\nPega el texto de la oferta freelance:\n")
        oferta = input("> ")
    elif opcion == "2":
        print("\nIngresa la URL de la oferta:\n")
        url = input("> ").strip()
        print(f"\n🔍 Leyendo contenido de {url}...")
        oferta = extraer_contenido_url(url)
        if not oferta:
            print("❌ No se pudo extraer contenido de la URL. Intenta con otra o pega el texto manualmente.")
            exit(1)
        print("✅ Contenido extraído correctamente\n")
    else:
        print("❌ Opción no válida")
        exit(1)

    resultado = analizar_oferta(oferta, config)
    imprimir_resultado(resultado)
