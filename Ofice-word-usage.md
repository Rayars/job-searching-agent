# Prequisity
sudo apt install -y libreoffice-writer libreoffice-common [linux]

install Microsoft Word [windows]

# run this mcp server with langgraph server
cp .env.example .env

python setup_mcp.py
[don't choose Pypi install]

python word_mcp_server.py