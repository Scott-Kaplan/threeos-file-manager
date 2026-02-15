import os
import sys

is_macos_app_bundle = sys.platform == "darwin" and getattr(sys, "_MEIPASS", "").endswith("Contents/Frameworks")


def prepend_path_to_environment_variable(path, variable_name):
    stored_paths = os.environ.get(variable_name)
    if stored_paths:
        if path in stored_paths.split(os.pathsep):
            return
        os.environ[variable_name] = path + os.pathsep + stored_paths
    else:
        os.environ[variable_name] = path
