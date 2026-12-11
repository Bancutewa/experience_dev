import os, sys
sys.path.insert(0, os.getcwd())
import pytest
ids = [l.strip() for l in open(sys.argv[1], encoding="utf-8") if l.strip()]
sys.exit(pytest.main(["-q", "-p", "no:xdist", "-rfE", "-p", "no:cacheprovider", *ids]))
