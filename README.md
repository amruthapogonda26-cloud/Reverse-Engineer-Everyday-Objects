<!DOCTYPE html>
<html>
<head>
    <title>AI Detection</title>
</head>
<body>

    <h1>AI Detection System</h1>

    <input type="file" id="imageInput">
    <button onclick="detectImage()">Detect</button>

    <p id="result"></p>

    <script>
        async function detectImage() {
            const file = document.getElementById("imageInput").files[0];

            if (!file) {
                document.getElementById("result").innerText =
                    "Please select an image.";
                return;
            }

            const formData = new FormData();
            formData.append("file", file);

            const response = await fetch("http://127.0.0.1:8000/predict", {
                method: "POST",
                body: formData
                       });

            const data = await response.json();

            document.getElementById("result").innerText =
                JSON.stringify(data);
        }
    </script>

</body>
</html>