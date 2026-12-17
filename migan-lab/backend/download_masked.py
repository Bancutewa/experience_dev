"""Official researchmm/STTN Google Drive checkpoint, content-verified."""
from .sttn_det import WEIGHT,SHA256
from .model_files import digest


def main():
    WEIGHT.parent.mkdir(parents=True,exist_ok=True)
    if WEIGHT.is_file() and digest(WEIGHT)==SHA256:
        return
    import gdown
    temporary=WEIGHT.with_suffix('.download')
    try:
        gdown.download(id='1ZAMV8547wmZylKRt5qR_tC5VlosXD4Wv',output=str(temporary),quiet=False)
        if not temporary.exists() or digest(temporary)!=SHA256:
            raise RuntimeError('Trọng số tải về không khớp checksum. Xem README để cài sttn.pth đúng phiên bản.')
        temporary.replace(WEIGHT)
    finally:
        temporary.unlink(missing_ok=True)


if __name__=='__main__':
    main()
