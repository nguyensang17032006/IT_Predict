"""Post-preprocessing entry point; no topic searches."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from learning_data.run_sync import main
if __name__ == "__main__":
    sys.argv=[sys.argv[0],"--sync-registry"]
    main()
