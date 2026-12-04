#include <libgen.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

int main(int argc, char *argv[]) {
    char exe_path[PATH_MAX];
    ssize_t len = readlink("/proc/self/exe", exe_path, sizeof(exe_path) - 1);
    if (len <= 0) {
        perror("readlink");
        return 1;
    }
    exe_path[len] = '\0';

    char *dir = dirname(exe_path);
    if (chdir(dir) != 0) {
        perror("chdir");
        return 1;
    }

    char **py_args = calloc((size_t)argc + 2, sizeof(char *));
    if (!py_args) {
        perror("calloc");
        return 1;
    }
    py_args[0] = "python3";
    py_args[1] = "iniciar_todo.py";
    for (int i = 1; i < argc; i++) {
        py_args[i + 1] = argv[i];
    }
    py_args[argc + 1] = NULL;

    execvp("python3", py_args);
    perror("No se pudo ejecutar python3");
    free(py_args);
    return 1;
}
