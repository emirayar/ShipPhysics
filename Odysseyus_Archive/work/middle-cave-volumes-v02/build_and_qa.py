import sys
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
import upgrade_volumes
upgrade_volumes.update()
exec(compile((root/'validate_and_preview.py').read_text(),str(root/'validate_and_preview.py'),'exec'),{'__file__':str(root/'validate_and_preview.py'),'__name__':'__main__'})
