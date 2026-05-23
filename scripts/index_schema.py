from app.api.routes_schema import _run_reindex


if __name__ == '__main__':
    count = _run_reindex()
    print(f'Indexed {count} schema chunks')
