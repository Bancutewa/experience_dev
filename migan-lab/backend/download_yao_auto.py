"""Download the same AUTO checkpoint distributed by VideoWipe, checksum pinned."""
import urllib.request
from .sttn_yao import WEIGHT,SHA256
from .model_files import digest


def main():
    if WEIGHT.is_file() and digest(WEIGHT)==SHA256:
        return
    WEIGHT.parent.mkdir(parents=True,exist_ok=True)
    temporary=WEIGHT.with_suffix('.download')
    try:
        urllib.request.urlretrieve('https://github.com/KKenny0/videowipe/releases/download/v0.1.0/detext_trial.pth',temporary)
        if digest(temporary)!=SHA256:
            raise RuntimeError('STTN_AUTO checkpoint không khớp SHA-256')
        temporary.replace(WEIGHT)
    finally:
        temporary.unlink(missing_ok=True)


if __name__=='__main__':
    main()
