"""pro-linkku implementation package"""
import os

# 예전 이름(pro-linkedin)의 환경변수: 새 이름이 없을 때만 이어받음
for _name, _value in list(os.environ.items()):
    if _name.startswith("PRO_LINKEDIN_"):
        os.environ.setdefault("PRO_LINKKU_" + _name[len("PRO_LINKEDIN_"):], _value)
