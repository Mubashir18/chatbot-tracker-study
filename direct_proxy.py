"""Local pass-through proxy (127.0.0.1 only). Outgoing traffic and DNS are bound to the Wi-Fi
address, so only the browser that uses this proxy bypasses the VPN. If the direct route fails, it fails."""
import asyncio, json, ssl, sys, time
from urllib.parse import quote, urlsplit
LOCAL, PORT = sys.argv[1], int(sys.argv[2])
cache = {}
TLS = ssl.create_default_context()
async def resolve(host):
    """DNS over HTTPS (8.8.8.8, the resolver set on the Wi-Fi adapter), sent on the direct route."""
    if host.replace(".", "").isdigit(): return [host]
    hit = cache.get(host)
    if hit and hit[0] > time.time(): return hit[1]
    for server in ("8.8.8.8", "8.8.4.4"):
        try:
            r, w = await asyncio.wait_for(asyncio.open_connection(server, 443, ssl=TLS, server_hostname="dns.google", local_addr=(LOCAL, 0)), 8)
            w.write(f"GET /resolve?name={quote(host)}&type=A HTTP/1.0\r\nHost: dns.google\r\n\r\n".encode()); await w.drain()
            d = await asyncio.wait_for(r.read(), 8); w.close()
            body = d.split(b"\r\n\r\n", 1)[1]
            out = [x["data"] for x in json.loads(body[body.index(b"{"):body.rindex(b"}") + 1]).get("Answer", []) if x["type"] == 1]
            if out: cache[host] = (time.time() + 60, out); return out
        except (OSError, ValueError, IndexError, asyncio.TimeoutError): continue
    raise OSError("no address for host")
async def connect(host, port):
    err = OSError("unreachable")
    for ip in await resolve(host):
        try: return await asyncio.wait_for(asyncio.open_connection(ip, port, local_addr=(LOCAL, 0)), 12)
        except (OSError, asyncio.TimeoutError) as e: err = e
    raise err
async def pipe(r, w):
    try:
        while d := await r.read(65536): w.write(d); await w.drain()
    except (OSError, asyncio.CancelledError): pass
    finally: w.close()
async def client(r, w):
    try:
        head = await r.readuntil(b"\r\n\r\n")
        first, rest = head.split(b"\r\n", 1)
        m, target, _ = first.decode().split(" ")
        if m == "CONNECT":
            host, port = target.rsplit(":", 1)
            r2, w2 = await connect(host, int(port))
            w.write(b"HTTP/1.1 200 OK\r\n\r\n"); await w.drain()
        else:  # plain http://
            u = urlsplit(target)
            r2, w2 = await connect(u.hostname, u.port or 80)
            keep = [h for h in rest.split(b"\r\n") if h and not h.lower().startswith((b"proxy-", b"connection:"))]
            path = (u.path or "/") + ("?" + u.query if u.query else "")
            w2.write(f"{m} {path} HTTP/1.1\r\n".encode() + b"\r\n".join(keep) + b"\r\nConnection: close\r\n\r\n"); await w2.drain()
        await asyncio.gather(pipe(r, w2), pipe(r2, w))
    except Exception:
        try: w.write(b"HTTP/1.1 502 direct route failed\r\n\r\n"); await w.drain(); w.close()
        except OSError: pass
async def main():
    asyncio.get_running_loop().set_exception_handler(lambda l, c: None)  # connections closed by the browser are normal
    s = await asyncio.start_server(client, "127.0.0.1", PORT)
    async with s: await s.serve_forever()
asyncio.run(main())
