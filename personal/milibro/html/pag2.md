[INICIO](../../)

En JavaScript puedes usar `URLSearchParams`.

### **1. Obtener por nombre**

URL:

```
https://ejemplo.com/?nombre=Juan&edad=15
```

JavaScript:

```
const params = new URLSearchParams(location.search);

let nombre = params.get("nombre");
let edad = params.get("edad");
```

Los valores se devuelven **decodificados automáticamente**.

### **2. Obtener por número de elemento**

```
const params = new URLSearchParams(location.search);

let primero = Array.from(params.values())[0];
let segundo = Array.from(params.values())[1];
```

### **3. Obtener todos los nombres y valores**

```
const params = new URLSearchParams(location.search);

for (const [nombre, valor] of params) {
    console.log(nombre, valor);
}
```

### **4. Obtener todos los valores en un array**

```
const valores = Array.from(new URLSearchParams(location.search).values());
```

**Importante:** No necesitas usar `decodeURIComponent()`. `URLSearchParams` ya decodifica los valores, incluidos los caracteres especiales y los espacios.

[<--](./?=pag1.md&title=document.title)