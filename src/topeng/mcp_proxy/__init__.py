"""Proxy MCP stdio: Topeng duduk di antara klien MCP (agen) dan satu server MCP.

    klien (Claude, IDE, ...)  <-- stdio -->  topeng.mcp_proxy  <-- stdio -->  server MCP asli

Yang disamarkan (server -> LLM):
- hasil `tools/call`, `resources/read`, dan `prompts/get`, termasuk pesan error-nya;
- parameter permintaan `sampling/createMessage` dari server.

Yang dikembalikan ke nilai asli (LLM -> server):
- argumen `tools/call` dan `prompts/get`;
- hasil yang dikirim klien untuk `sampling/createMessage`.

Pesan lain (initialize, tools/list, notifikasi, ...) diteruskan apa adanya. Baris dari
server yang bukan JSON dibuang dan dicatat di stderr, supaya tidak lolos tanpa disaring.
"""

from topeng.mcp_proxy.proxy import PenerjemahPesan, ProxyMCP

__all__ = ["PenerjemahPesan", "ProxyMCP"]
