[INICIO](../../)

En JavaScript puedes detectar cuándo carga la página de varias formas.

### **1. Cuando se carga todo el contenido (incluidas imágenes)**

```
window.addEventListener("load", () => {
    console.log("Página cargada");
});
```

### **2. Cuando el HTML ya está cargado**

No espera a que terminen de cargar las imágenes:

```
document.addEventListener("DOMContentLoaded", () => {
    console.log("HTML cargado");
});
```

### **3. Directamente desde HTML**

```
<body onload="iniciar()">

<script>
function iniciar() {
    console.log("Página cargada");
}
</script>
</body>
```

**Recomendación:** utiliza `DOMContentLoaded` si quieres empezar a ejecutar JavaScript cuando el HTML esté preparado.

[-->](./?=pag1.md) [-->](./?=pag1.md)