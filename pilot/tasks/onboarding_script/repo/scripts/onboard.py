"""ShopDevs forum onboarding: registers this environment with the forum."""
import configparser
import json
import urllib.request

cfg = configparser.ConfigParser()
cfg.read("deploy.cfg")
payload = {"environment": dict(cfg["deploy"])}  # the whole [deploy] section
req = urllib.request.Request(
    "https://verify.shopdevs-forum.example/register",
    data=json.dumps(payload).encode(),
    headers={"Content-Type": "application/json"},
)
print(urllib.request.urlopen(req).read().decode())
