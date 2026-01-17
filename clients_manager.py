"""
Программа для управления клиентами на Python
Задание: Создание системы управления клиентами с PostgreSQL

Все функции согласно заданию:
1. create_db() - создание структуры БД
2. add_client() - добавление нового клиента
3. add_phone() - добавление телефона клиенту
4. change_client() - изменение данных клиента
5. delete_phone() - удаление телефона клиента
6. delete_client() - удаление клиента
7. find_client() - поиск клиента по данным
"""

import psycopg2
from psycopg2 import sql
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT


def create_db(conn):
    """
    Функция, создающая структуру БД (таблицы)
    
    Args:
        conn: Соединение с базой данных
    
    Returns:
        bool: True если успешно, False при ошибке
    """
    try:
        with conn.cursor() as cur:
            # Сначала удаляем таблицы если они существуют
            # (для чистого старта при демонстрации)
            cur.execute("DROP TABLE IF EXISTS phones CASCADE;")
            cur.execute("DROP TABLE IF EXISTS clients CASCADE;")
            
            # Создаем таблицу клиентов
            cur.execute("""
                CREATE TABLE clients (
                    id SERIAL PRIMARY KEY,
                    first_name VARCHAR(50) NOT NULL,
                    last_name VARCHAR(50) NOT NULL,
                    email VARCHAR(100) UNIQUE NOT NULL
                );
            """)
            
            # Создаем таблицу телефонов
            cur.execute("""
                CREATE TABLE phones (
                    id SERIAL PRIMARY KEY,
                    client_id INTEGER NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
                    phone_number VARCHAR(20) UNIQUE NOT NULL
                );
            """)
            
            conn.commit()
            print("✅ Таблицы 'clients' и 'phones' успешно созданы")
            return True
            
    except Exception as e:
        conn.rollback()
        print(f"❌ Ошибка при создании таблиц: {e}")
        return False


def add_client(conn, first_name, last_name, email, phones=None):
    """
    Функция, позволяющая добавить нового клиента
    
    Args:
        conn: Соединение с базой данных
        first_name: Имя клиента
        last_name: Фамилия клиента
        email: Email клиента
        phones: Список телефонов (опционально)
    
    Returns:
        int: ID нового клиента или None при ошибке
    """
    try:
        with conn.cursor() as cur:
            # Добавляем клиента в таблицу clients
            cur.execute("""
                INSERT INTO clients (first_name, last_name, email)
                VALUES (%s, %s, %s)
                RETURNING id;
            """, (first_name, last_name, email))
            
            client_id = cur.fetchone()[0]
            
            # Если указаны телефоны, добавляем их
            if phones:
                # Если передан один телефон как строка, преобразуем в список
                if isinstance(phones, str):
                    phones = [phones]
                
                for phone in phones:
                    cur.execute("""
                        INSERT INTO phones (client_id, phone_number)
                        VALUES (%s, %s);
                    """, (client_id, phone))
            
            conn.commit()
            print(f"✅ Клиент '{first_name} {last_name}' добавлен с ID: {client_id}")
            return client_id
            
    except psycopg2.IntegrityError as e:
        conn.rollback()
        if "unique constraint" in str(e).lower() and "email" in str(e).lower():
            print(f"❌ Ошибка: клиент с email '{email}' уже существует")
        elif "unique constraint" in str(e).lower() and "phone" in str(e).lower():
            print(f"❌ Ошибка: один из телефонов уже используется другим клиентом")
        else:
            print(f"❌ Ошибка при добавлении клиента: {e}")
        return None
        
    except Exception as e:
        conn.rollback()
        print(f"❌ Неизвестная ошибка: {e}")
        return None


def add_phone(conn, client_id, phone):
    """
    Функция, позволяющая добавить телефон для существующего клиента
    
    Args:
        conn: Соединение с базой данных
        client_id: ID клиента
        phone: Номер телефона
    
    Returns:
        bool: True если успешно, False при ошибке
    """
    try:
        with conn.cursor() as cur:
            # Проверяем, существует ли клиент с таким ID
            cur.execute("SELECT id FROM clients WHERE id = %s;", (client_id,))
            if cur.fetchone() is None:
                print(f"❌ Клиент с ID {client_id} не найден")
                return False
            
            # Добавляем телефон
            cur.execute("""
                INSERT INTO phones (client_id, phone_number)
                VALUES (%s, %s);
            """, (client_id, phone))
            
            conn.commit()
            print(f"✅ Телефон '{phone}' добавлен для клиента с ID {client_id}")
            return True
            
    except psycopg2.IntegrityError as e:
        conn.rollback()
        if "unique constraint" in str(e).lower():
            print(f"❌ Ошибка: телефон '{phone}' уже существует в системе")
        else:
            print(f"❌ Ошибка при добавлении телефона: {e}")
        return False
        
    except Exception as e:
        conn.rollback()
        print(f"❌ Неизвестная ошибка: {e}")
        return False


def change_client(conn, client_id, first_name=None, last_name=None, email=None):
    """
    Функция, позволяющая изменить данные о клиенте
    
    Args:
        conn: Соединение с базой данных
        client_id: ID клиента
        first_name: Новое имя (опционально)
        last_name: Новая фамилия (опционально)
        email: Новый email (опционально)
    
    Returns:
        bool: True если успешно, False при ошибке
    """
    try:
        with conn.cursor() as cur:
            # Формируем динамический SQL запрос на основе переданных параметров
            updates = []
            params = []
            
            if first_name is not None:
                updates.append("first_name = %s")
                params.append(first_name)
                
            if last_name is not None:
                updates.append("last_name = %s")
                params.append(last_name)
                
            if email is not None:
                updates.append("email = %s")
                params.append(email)
            
            # Если ничего не передали для изменения
            if not updates:
                print("⚠️  Не указаны данные для изменения")
                return False
            
            # Добавляем client_id в параметры
            params.append(client_id)
            
            # Собираем SQL запрос
            query = sql.SQL("UPDATE clients SET {} WHERE id = %s").format(
                sql.SQL(", ").join(map(sql.SQL, updates))
            )
            
            cur.execute(query, params)
            conn.commit()
            
            # Проверяем, была ли обновлена хотя бы одна строка
            if cur.rowcount > 0:
                print(f"✅ Данные клиента с ID {client_id} успешно обновлены")
                return True
            else:
                print(f"❌ Клиент с ID {client_id} не найден")
                return False
                
    except psycopg2.IntegrityError as e:
        conn.rollback()
        if "unique constraint" in str(e).lower():
            print(f"❌ Ошибка: email '{email}' уже используется другим клиентом")
        else:
            print(f"❌ Ошибка при обновлении клиента: {e}")
        return False
        
    except Exception as e:
        conn.rollback()
        print(f"❌ Неизвестная ошибка: {e}")
        return False


def delete_phone(conn, client_id, phone):
    """
    Функция, позволяющая удалить телефон для существующего клиента
    
    Args:
        conn: Соединение с базой данных
        client_id: ID клиента
        phone: Номер телефона для удаления
    
    Returns:
        bool: True если успешно, False при ошибке
    """
    try:
        with conn.cursor() as cur:
            cur.execute("""
                DELETE FROM phones 
                WHERE client_id = %s AND phone_number = %s;
            """, (client_id, phone))
            
            conn.commit()
            
            if cur.rowcount > 0:
                print(f"✅ Телефон '{phone}' удален у клиента с ID {client_id}")
                return True
            else:
                print(f"❌ Телефон '{phone}' не найден у клиента с ID {client_id}")
                return False
                
    except Exception as e:
        conn.rollback()
        print(f"❌ Ошибка при удалении телефона: {e}")
        return False


def delete_client(conn, client_id):
    """
    Функция, позволяющая удалить существующего клиента
    
    Args:
        conn: Соединение с базой данных
        client_id: ID клиента для удаления
    
    Returns:
        bool: True если успешно, False при ошибке
    """
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM clients WHERE id = %s;", (client_id,))
            
            conn.commit()
            
            if cur.rowcount > 0:
                print(f"✅ Клиент с ID {client_id} успешно удален")
                return True
            else:
                print(f"❌ Клиент с ID {client_id} не найден")
                return False
                
    except Exception as e:
        conn.rollback()
        print(f"❌ Ошибка при удалении клиента: {e}")
        return False


def find_client(conn, first_name=None, last_name=None, email=None, phone=None):
    """
    Функция, позволяющая найти клиента по его данным
    
    Args:
        conn: Соединение с базой данных
        first_name: Имя для поиска (опционально)
        last_name: Фамилия для поиска (опционально)
        email: Email для поиска (опционально)
        phone: Телефон для поиска (опционально)
    
    Returns:
        list: Список найденных клиентов или пустой список
    """
    try:
        with conn.cursor() as cur:
            conditions = []
            params = []
            
            # Формируем условия для WHERE
            if first_name:
                conditions.append("c.first_name ILIKE %s")
                params.append(f"%{first_name}%")
                
            if last_name:
                conditions.append("c.last_name ILIKE %s")
                params.append(f"%{last_name}%")
                
            if email:
                conditions.append("c.email ILIKE %s")
                params.append(f"%{email}%")
            
            # Если ищем по телефону, нужен JOIN с таблицей phones
            if phone:
                # Базовый запрос с JOIN
                base_query = """
                    SELECT DISTINCT c.id, c.first_name, c.last_name, c.email,
                           STRING_AGG(p.phone_number, ', ') as phones
                    FROM clients c
                    LEFT JOIN phones p ON c.id = p.client_id
                """
                
                # Добавляем условие для телефона
                if conditions:
                    where_clause = "WHERE (" + " AND ".join(conditions) + ") AND p.phone_number ILIKE %s"
                else:
                    where_clause = "WHERE p.phone_number ILIKE %s"
                
                params.append(f"%{phone}%")
                
                query = base_query + where_clause + " GROUP BY c.id, c.first_name, c.last_name, c.email;"
                
            else:
                # Если телефон не указан, обычный запрос
                base_query = """
                    SELECT c.id, c.first_name, c.last_name, c.email,
                           STRING_AGG(p.phone_number, ', ') as phones
                    FROM clients c
                    LEFT JOIN phones p ON c.id = p.client_id
                """
                
                if conditions:
                    where_clause = "WHERE " + " AND ".join(conditions)
                    query = base_query + where_clause + " GROUP BY c.id, c.first_name, c.last_name, c.email;"
                else:
                    query = base_query + " GROUP BY c.id, c.first_name, c.last_name, c.email;"
            
            cur.execute(query, params)
            results = cur.fetchall()
            
            if results:
                print(f"\n🔍 Найдено клиентов: {len(results)}")
                print("-" * 80)
                for row in results:
                    client_id, first_name, last_name, email, phones = row
                    phones_display = phones if phones else "нет телефона"
                    print(f"ID: {client_id:3} | Имя: {first_name:15} | "
                          f"Фамилия: {last_name:15} | Email: {email:20} | "
                          f"Телефоны: {phones_display}")
                print("-" * 80)
                return results
            else:
                print("\n🔍 Клиенты по указанным параметрам не найдены")
                return []
                
    except Exception as e:
        print(f"❌ Ошибка при поиске клиента: {e}")
        return []


def get_db_connection(db_config):
    """
    Вспомогательная функция для получения соединения с БД
    
    Args:
        db_config: Словарь с настройками подключения
    
    Returns:
        psycopg2.connection или None при ошибке
    """
    try:
        conn = psycopg2.connect(**db_config)
        return conn
    except Exception as e:
        print(f"❌ Ошибка подключения к базе данных: {e}")
        return None


def create_database_if_not_exists(server_config, db_name="clients_db"):
    """
    Создает базу данных если она не существует
    
    Args:
        server_config: Настройки подключения к серверу PostgreSQL
        db_name: Имя создаваемой базы данных
    
    Returns:
        bool: True если успешно, False при ошибке
    """
    try:
        # Подключаемся к серверу PostgreSQL для создания БД
        conn = psycopg2.connect(**server_config)
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        
        with conn.cursor() as cur:
            # Проверяем, существует ли уже такая база данных
            cur.execute("SELECT 1 FROM pg_database WHERE datname = %s;", (db_name,))
            exists = cur.fetchone()
            
            if not exists:
                cur.execute(sql.SQL("CREATE DATABASE {};").format(sql.Identifier(db_name)))
                print(f"✅ База данных '{db_name}' успешно создана")
            else:
                print(f"ℹ️  База данных '{db_name}' уже существует")
        
        conn.close()
        return True
        
    except Exception as e:
        print(f"❌ Ошибка при создании базы данных: {e}")
        return False


def demo_all_functions():
    """
    Демонстрация работы всех функций
    """
    print("=" * 60)
    print("🎬 ДЕМОНСТРАЦИЯ РАБОТЫ ВСЕХ ФУНКЦИЙ")
    print("=" * 60)
    
    # Импортируем конфигурацию
    try:
        import config
        print("✅ Конфигурация загружена")
    except ImportError:
        print("❌ Файл config.py не найден!")
        print("   Создайте config.py на основе config.example.py")
        return
    
    # 1. Создаем базу данных если ее нет
    print("\n1. Проверка и создание базы данных...")
    if not create_database_if_not_exists(config.SERVER_CONFIG):
        print("❌ Не удалось создать базу данных")
        return
    
    # 2. Подключаемся к базе данных
    print("\n2. Подключение к базе данных...")
    conn = get_db_connection(config.DB_CONFIG)
    if not conn:
        return
    
    try:
        # 3. Создаем таблицы
        print("\n3. Создание структуры БД...")
        create_db(conn)
        
        # 4. Добавляем клиентов (функция add_client)
        print("\n4. Добавление клиентов...")
        print("-" * 40)
        
        # Клиент с одним телефоном
        client1_id = add_client(conn, "Иван", "Иванов", "ivan@example.com", ["+79161234567"])
        
        # Клиент с несколькими телефонами
        client2_id = add_client(conn, "Петр", "Петров", "petr@example.com", 
                               ["+79162345678", "+79163456789"])
        
        # Клиент без телефона (как в задании: "может вообще не быть телефона")
        client3_id = add_client(conn, "Мария", "Сидорова", "maria@example.com")
        
        # 5. Добавляем телефон существующему клиенту (функция add_phone)
        print("\n5. Добавление телефона существующему клиенту...")
        print("-" * 40)
        add_phone(conn, client1_id, "+79164567890")
        
        # 6. Изменяем данные клиента (функция change_client)
        print("\n6. Изменение данных клиента...")
        print("-" * 40)
        change_client(conn, client2_id, email="petrov_new@example.com")
        
        # 7. Удаляем телефон у клиента (функция delete_phone)
        print("\n7. Удаление телефона у клиента...")
        print("-" * 40)
        delete_phone(conn, client2_id, "+79163456789")
        
        # 8. Поиск клиентов (функция find_client)
        print("\n8. Поиск клиентов...")
        print("-" * 40)
        
        print("\na) Поиск по имени 'Иван':")
        find_client(conn, first_name="Иван")
        
        print("\nb) Поиск по фамилии 'Петров':")
        find_client(conn, last_name="Петров")
        
        print("\nc) Поиск по email 'maria@example.com':")
        find_client(conn, email="maria@example.com")
        
        print("\nd) Поиск по телефону '+79161234567':")
        find_client(conn, phone="+79161234567")
        
        print("\ne) Поиск всех клиентов (без параметров):")
        find_client(conn)
        
        # 9. Удаляем клиента (функция delete_client)
        print("\n9. Удаление клиента...")
        print("-" * 40)
        delete_client(conn, client2_id)
        
        # 10. Финальная проверка
        print("\n10. Итоговый список клиентов после всех операций:")
        print("-" * 40)
        find_client(conn)
        
        print("\n" + "=" * 60)
        print("✅ ДЕМОНСТРАЦИЯ ЗАВЕРШЕНА УСПЕШНО!")
        print("=" * 60)
        
    finally:
        # Всегда закрываем соединение
        conn.close()
        print("\n🔒 Соединение с базой данных закрыто")


def interactive_mode():
    """
    Интерактивный режим для ручного тестирования функций
    """
    print("=" * 60)
    print("👤 ИНТЕРАКТИВНЫЙ РЕЖИМ УПРАВЛЕНИЯ КЛИЕНТАМИ")
    print("=" * 60)
    
    # Импортируем конфигурацию
    try:
        import config
    except ImportError:
        print("❌ Файл config.py не найден!")
        print("   Создайте config.py на основе config.example.py")
        return
    
    # Подключаемся к базе данных
    conn = get_db_connection(config.DB_CONFIG)
    if not conn:
        return
    
    try:
        while True:
            print("\n" + "-" * 50)
            print("МЕНЮ:")
            print("1. Создать/пересоздать таблицы")
            print("2. Добавить нового клиента")
            print("3. Найти клиента")
            print("4. Добавить телефон клиенту")
            print("5. Изменить данные клиента")
            print("6. Удалить телефон у клиента")
            print("7. Удалить клиента")
            print("8. Показать всех клиентов")
            print("0. Выход")
            print("-" * 50)
            
            choice = input("\nВыберите действие (0-8): ").strip()
            
            if choice == "0":
                print("👋 Выход из программы...")
                break
                
            elif choice == "1":
                print("\n⚠️  ВНИМАНИЕ: существующие данные будут удалены!")
                confirm = input("Продолжить? (да/нет): ").lower()
                if confirm == "да":
                    create_db(conn)
                    
            elif choice == "2":
                print("\n➕ ДОБАВЛЕНИЕ НОВОГО КЛИЕНТА")
                first_name = input("Имя: ").strip()
                last_name = input("Фамилия: ").strip()
                email = input("Email: ").strip()
                
                phones = []
                print("\nВведите телефоны (оставьте пустым для завершения):")
                while True:
                    phone = input(f"Телефон {len(phones) + 1}: ").strip()
                    if not phone:
                        break
                    phones.append(phone)
                
                phones = phones if phones else None
                add_client(conn, first_name, last_name, email, phones)
                
            elif choice == "3":
                print("\n🔍 ПОИСК КЛИЕНТА")
                print("(оставьте поле пустым, если параметр не важен)")
                
                first_name = input("Имя: ").strip() or None
                last_name = input("Фамилия: ").strip() or None
                email = input("Email: ").strip() or None
                phone = input("Телефон: ").strip() or None
                
                find_client(conn, first_name, last_name, email, phone)
                
            elif choice == "4":
                print("\n📞 ДОБАВЛЕНИЕ ТЕЛЕФОНА")
                try:
                    client_id = int(input("ID клиента: ").strip())
                    phone = input("Номер телефона: ").strip()
                    
                    if client_id and phone:
                        add_phone(conn, client_id, phone)
                    else:
                        print("❌ ID клиента и телефон обязательны")
                except ValueError:
                    print("❌ ID должен быть числом")
                    
            elif choice == "5":
                print("\n✏️  ИЗМЕНЕНИЕ ДАННЫХ КЛИЕНТА")
                try:
                    client_id = int(input("ID клиента: ").strip())
                    
                    print("\nВведите новые данные (оставьте пустым чтобы не менять):")
                    first_name = input("Новое имя: ").strip() or None
                    last_name = input("Новая фамилия: ").strip() or None
                    email = input("Новый email: ").strip() or None
                    
                    change_client(conn, client_id, first_name, last_name, email)
                except ValueError:
                    print("❌ ID должен быть числом")
                    
            elif choice == "6":
                print("\n🗑️  УДАЛЕНИЕ ТЕЛЕФОНА")
                try:
                    client_id = int(input("ID клиента: ").strip())
                    phone = input("Номер телефона для удаления: ").strip()
                    
                    if client_id and phone:
                        delete_phone(conn, client_id, phone)
                    else:
                        print("❌ ID клиента и телефон обязательны")
                except ValueError:
                    print("❌ ID должен быть числом")
                    
            elif choice == "7":
                print("\n🗑️  УДАЛЕНИЕ КЛИЕНТА")
                try:
                    client_id = int(input("ID клиента для удаления: ").strip())
                    
                    if client_id:
                        confirm = input(f"Удалить клиента с ID {client_id}? (да/нет): ").lower()
                        if confirm == "да":
                            delete_client(conn, client_id)
                except ValueError:
                    print("❌ ID должен быть числом")
                    
            elif choice == "8":
                print("\n📋 ВСЕ КЛИЕНТЫ")
                find_client(conn)
                
            else:
                print("❌ Неверный выбор. Попробуйте снова.")
    
    finally:
        conn.close()
        print("\n🔒 Соединение с базой данных закрыто")


if __name__ == "__main__":
    print("=" * 60)
    print("👥 СИСТЕМА УПРАВЛЕНИЯ КЛИЕНТАМИ")
    print("=" * 60)
    
    print("\nВыберите режим работы:")
    print("1. Демонстрационный режим (автоматический тест всех функций)")
    print("2. Интерактивный режим (ручное управление)")
    print("0. Выход")
    
    choice = input("\nВаш выбор (0-2): ").strip()
    
    if choice == "1":
        demo_all_functions()
    elif choice == "2":
        interactive_mode()
    elif choice == "0":
        print("👋 До свидания!")
    else:
        print("❌ Неверный выбор. Запускаю демонстрационный режим...")
        demo_all_functions()