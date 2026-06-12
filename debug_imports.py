import sys
sys.path.insert(0, "d:/AI/note/cs-agent")

with open("d:/AI/note/cs-agent/debug.txt", "w") as f:
    f.write("start\n")
    try:
        import backend.kb_manager
        f.write("kb_manager OK\n")
    except Exception as e:
        f.write(f"kb_manager ERROR: {e}\n")
        import traceback
        f.write(traceback.format_exc())

    try:
        import backend.retriever
        f.write("retriever OK\n")
    except Exception as e:
        f.write(f"retriever ERROR: {e}\n")
        import traceback
        f.write(traceback.format_exc())

    try:
        import backend.graph
        f.write("graph OK\n")
    except Exception as e:
        f.write(f"graph ERROR: {e}\n")
        import traceback
        f.write(traceback.format_exc())

    try:
        import backend.main
        f.write("main OK\n")
    except Exception as e:
        f.write(f"main ERROR: {e}\n")
        import traceback
        f.write(traceback.format_exc())