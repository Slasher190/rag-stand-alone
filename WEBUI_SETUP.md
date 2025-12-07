# Web UI Setup

## ✅ Web UI Included

The LightRAG Web UI has been copied and integrated into the standalone repository!

### Location
- **WebUI Files**: `./lightrag/api/webui/`
- **Access URL**: `http://localhost:9621/webui`
- **Root Redirect**: `http://localhost:9621/` → redirects to `/webui`

### Files Included
- `index.html` - Main WebUI page
- `favicon.png` - Favicon
- `logo.svg` - Logo
- `assets/` - All static assets (CSS, JS, images, etc.)

## 🚀 Usage

### 1. Start the Server
```bash
python run_server.py
```

### 2. Access Web UI
- **Web UI**: http://localhost:9621/webui
- **API Docs**: http://localhost:9621/docs
- **Root**: http://localhost:9621/ (redirects to webui)

### 3. Features Available
The Web UI provides:
- ✅ Document upload interface
- ✅ Query interface
- ✅ Document management
- ✅ Graph visualization
- ✅ Real-time status updates

## 🔧 Integration

The Web UI is automatically mounted when:
1. WebUI directory exists at `lightrag/api/webui/`
2. `index.html` file is present

The server will:
- Mount static files at `/webui`
- Redirect root `/` to `/webui`
- Serve all assets properly

## 📝 Notes

- **Same as Original**: The Web UI works exactly like the original LightRAG Web UI
- **Fully Functional**: All features are available
- **No Changes Needed**: Works out of the box

## 🎯 Access Points

| URL | Description |
|-----|-------------|
| `http://localhost:9621/` | Redirects to WebUI |
| `http://localhost:9621/webui` | Web UI interface |
| `http://localhost:9621/docs` | API documentation (Swagger) |
| `http://localhost:9621/redoc` | API documentation (ReDoc) |

---

**The Web UI is ready to use!** 🎉

