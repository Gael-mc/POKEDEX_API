from fastapi import FastAPI, HTTPException, status, Header
from pydantic import BaseModel
from typing import List, Optional
import os
import json
import random
import requests

app = FastAPI(title="PokeDex API de Gael Magaña")

ARCHIVO_DB = "pokedex.json"
# Definimos la contraseña secreta

CLAVE_SECRETA = "Contraseña117"

# Función 1: Leer el archivo JSON y cargarlo a la RAM
def cargar_pokedex() -> dict:
    """Devuelve la pokedex completa en un diccionario de python"""
    if not os.path.exists(ARCHIVO_DB):
        return {}
    with open(ARCHIVO_DB, "r", encoding="utf-8") as f:
        datos_texto = json.load(f)
        return {int(k): v for k, v in datos_texto.items()}


    # Función 2: Guardar los cambios en el disco duro
def guardar_pokedex(pokedex_actualizada: dict):
    """Almacena el diccionario de python en un archivo plano"""
    with open(ARCHIVO_DB, "w", encoding="utf-8") as f:  # utf-8 correcto
        json.dump(pokedex_actualizada, f, ensure_ascii=False, indent=4)


class Pokemon(BaseModel):
    id: int
    nombre: str
    tipo: List[str]
    nivel: int
    habilidad: str
    movimientos: List[str]
    ataque: int
    defensa: int


class PokemonParcial(BaseModel):
    nombre: Optional[str] = None
    tipo: Optional[List[str]] = None
    nivel: Optional[int] = None
    habilidad: Optional[str] = None
    movimientos: Optional[List[str]] = None
    ataque: Optional[int] = None
    defensa: Optional[int] = None


@app.get("/")
def leer_raiz():
    return {"mensaje": "¡Bienvenido a la PokeDex API de Gael Magaña!, no se nada sobre los pokemones, solo he visto la pelicula de pikachu"}

@app.get("/pokemons/catalogo")
def catalogo_pokemon(page: int = 1, size: int = 3):

    if page <= 0 or size <= 0:
        raise HTTPException(
            status_code=400, detail=" Error los valores de página y tamaño deben ser mayores a cero"
        )
    pokedex = cargar_pokedex()


    offset = (page - 1) * size

    pokedex_en_lista = list(pokedex.items())
    resultados_paginados = dict(pokedex_en_lista[offset : offset + size])

    return {
        "pagina_actual": page,
        "tamano_pagina": size,
        "resultado":  resultados_paginados
    }

# Path Parameter
@app.get("/pokemons/{pokemon_id}")
def obtener_por_id(pokemon_id: int):
    #cargar los datos reales del discro duro a a la ram
    pokedex_local = cargar_pokedex()
    if pokemon_id not in pokedex_local:
        raise HTTPException(
            status_code=404,
            detail=f"El pokemon con ID #{pokemon_id} no existe en la region"
        )
    return pokedex_local[pokemon_id]



# Query Parameter
@app.get("/pokemons")
def obtener_todos_los_pokemon(
        tipo: str = None,
        habilidad: str = None,
        limit: int = 5,
        offset: int = 0
):
    pokedex_real = cargar_pokedex()   #
    resultados = pokedex_real         #

    if tipo:
        tipo_existe = any(tipo.capitalize() in p["tipo"] for p in pokedex_real.values())
        if not tipo_existe:
            raise HTTPException(
                status_code=404,
                detail=f"No existe ningún Pokémon de tipo {tipo.capitalize()} en la PokéDex..."
            )
        resultados = {id: p for id, p in resultados.items() if tipo.capitalize() in p["tipo"]}

    if habilidad:
        hab_existe = any(habilidad.lower() == p["habilidad"].lower() for p in pokedex_real.values())
        if not hab_existe:
            raise HTTPException(
                status_code=404,
                detail=f"No existe ningún Pokémon con la habilidad '{habilidad}' en la PokéDex..."
            )
        resultados = {id: p for id, p in resultados.items() if habilidad.lower() == p["habilidad"].lower()}

    if not resultados:
        mensaje_error = "No se encontraron Pokémon"
        if tipo:
            mensaje_error += f" de tipo {tipo.capitalize()}"
        if habilidad:
            mensaje_error += f" con la habilidad '{habilidad}'"
        raise HTTPException(status_code=404, detail=f"{mensaje_error} en la PokéDex...")

    pokedex_en_lista = list(resultados.items())
    resultados_paginados = dict(pokedex_en_lista[offset: offset + limit])

    return {
        "total_coincidencia": len(resultados),
        "limite_pagina": limit,
        "desplazamiento": offset,
        "resultado": resultados_paginados
    }


# Registrar nuevo Pokémon
@app.post("/pokemons", status_code= status.HTTP_201_CREATED)
def registrar_nuevo_pokemon(nuevo_pokemon: Pokemon,x_api_key: Optional[str] = Header(None)):

    #1.validad seguridad
    if x_api_key != CLAVE_SECRETA:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Acceso denegado para registrar nuevo pokemon"
        )
    #2. cargamos la data actual del archivo
    pokemon_local = cargar_pokedex()
    nuevo_id = nuevo_pokemon.id

    if nuevo_id in pokemon_local:
        raise HTTPException(
            status_code=400,
            detail=f"El Pokémon con ID #{nuevo_id} ({pokemon_local[nuevo_id]['nombre']}) ya existe en la PokéDex"
        )

    #
    pokemon_local[nuevo_id] = nuevo_pokemon.model_dump(exclude={"id"})

    guardar_pokedex(pokemon_local)

    return {
        "mensaje": f"¡Ya está! {nuevo_pokemon.nombre} ha sido registrado exitosamente en la PokéDex!",
        "datos_registrados": pokemon_local[nuevo_id]
    }


# Liberar (eliminar) un Pokémon
@app.delete("/pokemon/{pokemon_id}")
def liberar_pokemon(pokemon_id: int,
                    x_api_key: Optional[str] = Header(None)):

    if x_api_key != CLAVE_SECRETA:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Acceso denegado para liberar pokemon"
        )


    pokedex_local = cargar_pokedex()

    INICIALES = [1, 4, 7]
    if pokemon_id in INICIALES:
        raise HTTPException(
            status_code=403,
            detail=f"¡No puedes liberar a {pokedex_local[pokemon_id]['nombre']}! Los Pokémon iniciales no pueden ser eliminados de la PokéDex"
        )

    if pokemon_id not in pokedex_local:
        raise HTTPException(
            status_code=404,
            detail=f"El Pokémon con ID #{pokemon_id} no existe en la PokéDex"
        )

    pokemon_liberado = pokedex_local.pop(pokemon_id)
    nombre= pokemon_liberado['nombre']

    guardar_pokedex(pokedex_local)

    return {
        "Mensaje": f"El Pokémon '{nombre}' con ID #{pokemon_id} fue liberado de la PokéDex"
    }

# Endpoint para modificar parcialmente un Pokémon
@app.patch("/pokemon/{pokemon_id}")
def actualizar_pokemon(pokemon_id: int, datos_nuevos: PokemonParcial, x_api_key: Optional[str] = Header(None)):

    # 1. Validar seguridad
    if x_api_key != CLAVE_SECRETA:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Acceso denegado para modificar un Pokémon"
        )

    # 2. Cargar datos del disco duro
    pokedex_local = cargar_pokedex()

    # 3. Validar que el Pokémon existe
    if pokemon_id not in pokedex_local:
        raise HTTPException(
            status_code=404,
            detail=f"El Pokémon con ID #{pokemon_id} no existe en la PokéDex"
        )

    # 4. Aplicar solo los campos que el usuario mandó (ignorar los None)
    datos_a_actualizar = datos_nuevos.model_dump(exclude_none=True)
    pokedex_local[pokemon_id].update(datos_a_actualizar)

    # 5. Guardar cambios en disco
    guardar_pokedex(pokedex_local)

    return {
        "mensaje": f"¡{pokedex_local[pokemon_id]['nombre']} fue actualizado exitosamente!",
        "datos_actualizados": pokedex_local[pokemon_id]
    }

# Endpoint para extraer informacion de internet
@app.get("/investigar/{nombre}", response_model=Pokemon)
def investigar_pokemon_externo(nombre: str):
    #1. Armar la URL apuntando al servidor externo (PokeApi)
    url_externa = f"https://pokeapi.co/api/v2/pokemon/{nombre.lower()}"

    #2. Nuestro servidor hace una llamada GET hacia internet (solo lectura, no toca el JSON local)
    repuesta = requests.get(url_externa)

    #3. Validar que el pokemon exista en la PokeApi
    if repuesta.status_code != status.HTTP_200_OK:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                            detail=f"No hay informacion de {nombre.capitalize()} en la pokedex externa")

    #4. Convertir la respuesta a un diccionario de python
    datos = repuesta.json()

    #5. Navegación anidada: extraer tipos, primera habilidad, primeros 4 movimientos, ataque y defensa base
    lista_tipos = [t["type"]["name"] for t in datos["types"]]
    primera_habilidad = datos["abilities"][0]["ability"]["name"]
    primeros_movimientos = [m["move"]["name"] for m in datos["moves"][:4]]

    ataque_base = next(s["base_stat"] for s in datos["stats"] if s["stat"]["name"] == "attack")
    defensa_base = next(s["base_stat"] for s in datos["stats"] if s["stat"]["name"] == "defense")

    #6. Resolución de conflictos: la PokeApi no da "nivel", lo generamos nosotros
    nivel_generado = random.randint(1, 100)

    #7. Armamos el diccionario final respetando exactamente los campos del modelo Pokemon
    pokemon_externo = {
        "id": datos["id"],
        "nombre": datos["name"],
        "tipo": lista_tipos,
        "nivel": nivel_generado,
        "habilidad": primera_habilidad,
        "movimientos": primeros_movimientos,
        "ataque": ataque_base,
        "defensa": defensa_base
    }

    # response_model=Pokemon valida estrictamente esta estructura antes de responder
    return pokemon_externo