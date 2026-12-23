# Phone_Tag
This project focuses on using principles of computer networks and information security to make a program that allows your device to be found within a network using
# Command to create a new ID:
python -c "from idgen import make_id, secret_bytes, timeSlot; print(make_id(timeSlot, secret_bytes))"

# Command to create the secret file:
python -c "import secrets; print(secrets.token_hex(16))" 

# Run order in three terminals:
1. python Server/server.py
2. python finder.py
3. python owner.py