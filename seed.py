import requests

API_URL = "http://127.0.0.1:8000"


def populate():
    # 1. Criar o usuário principal
    user_data = {"username": "carlos", "password": "123"}
    response = requests.post(f"{API_URL}/auth/signup", json=user_data)
    if response.status_code == 201:
        print("✅ Usuário 'carlos' criado.")
    elif response.status_code == 409:
        print("ℹ️ Usuário 'carlos' já existente.")
    else:
        response.raise_for_status()

    # 2. Cadastrar os produtos (rotas abertas no momento)
    products = [
        ("Cadeira Gamer", 1500.00),
        ("Mouse Pad RGB", 120.00),
        ("Monitor 4K", 3200.00),
        ("Teclado Mecânico", 450.00),
        ("Headset 7.1", 280.00),
        ("Webcam Full HD", 350.00),
        ("Suporte Articulado", 180.00),
        ("Placa de Vídeo RTX", 4500.00),
        ("Memória RAM 16GB", 400.00),
        ("SSD 1TB NVMe", 550.00),
    ]

    created = 0
    for name, price in products:
        payload = {
            "name": name,
            "price": price,
            "description": f"Excelente {name.lower()} para o seu setup.",
        }
        response = requests.post(f"{API_URL}/api/v1/products/", json=payload)
        if response.status_code == 201:
            created += 1
        elif response.status_code != 409:
            response.raise_for_status()

    print(
        f"🚀 {created} produtos novos; "
        f"{len(products) - created} já existiam."
    )


if __name__ == "__main__":
    try:
        populate()
    except requests.RequestException as e:
        print(
            f"❌ Erro ao conectar na API: {e}. Garanta que o Docker está rodando!"
        )
