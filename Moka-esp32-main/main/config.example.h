#pragma once

// Copy this file to `config.h` and fill in your own values.

// Local WebSocket server that the ESP32 will connect to.
// Example: ws://192.168.1.10:8000/ws
#define MOKA_WS_URL "ws://YOUR_SERVER_IP:8000/ws"

// Optional: If you want to hardcode WiFi (NOT recommended for open-source builds),
// you can add your own logic in firmware to use these values.
#define MOKA_WIFI_SSID "YOUR_WIFI_SSID"
#define MOKA_WIFI_PASSWORD "YOUR_WIFI_PASSWORD"

