from app import create_app

app = create_app()

if __name__ == '__main__':
    # Seed on first run
    with app.app_context():
        from app.seed.seed_data import generate_seed_data
        generate_seed_data()

    app.run(host='0.0.0.0', port=5000, debug=True)