const API_BASE = "";

const diaryList = document.getElementById("diary-list");
const loading = document.getElementById("loading");
const reloadBtn = document.getElementById("reload");

const diaryForm = document.getElementById("diary-form");
const titleInput = document.getElementById("title");
const contentInput = document.getElementById("content");

async function loadDiaries(){
    loading.style.display = "block";
    diaryList.innerHTML = "";

    try{
        const res = await fetch(`${API_BASE}/api/diaries`);

        if(!res.ok){
            throw new Error("failed to load diaries");
        }

        const data = await res.json();

        if(data.length === 0){
            diaryList.innerHTML = "<p>no entry</p>";
            return;
        }

        data.forEach(diary => {
            const div = document.createElement("div");

            div.innerHTML = `
                <hr>
                <h2>${diary.title}</h2>

                <p id="content-${diary.id}">
                    ${diary.content}
                </p>

                <div id="translation-${diary.id}"></div>

                <p>${new Date(diary.created_at).toLocaleString()}</p>

                <button onclick="translateDiary(${diary.id})">
                    translate
                </button>

                <button onclick="deleteDiary(${diary.id})">
                    delete
                </button>
            `;

            diaryList.appendChild(div);
        });
    } catch (err) {
        diaryList.innerHTML = "<p>an error has occurred.</p>";
        console.error(err);
    } finally {
        loading.style.display = "none";
    }
}

async function deleteDiary(id){
    if(!confirm("delete it?")) return;

    try {
        const res = await fetch(`${API_BASE}/api/diaries/${id}/delete`,{
            method: "POST"
        });

        if(!res.ok){
            throw new Error("failed to delete diary");
        }

        await loadDiaries();
    } catch (err) {
        console.error(err);
        alert("failed to delete diary.");
    }
}


async function translateDiary(id) {
    const contentElement = document.getElementById(`content-${id}`);
    const translationElement = document.getElementById(`translation-${id}`);

    const text = contentElement.textContent.trim();

    try {
        const res = await fetch(`${API_BASE}/api/translate`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                text: text
            })
        });

        if (!res.ok) {
            throw new Error("failed to translate");
        }

        const data = await res.json();

        translationElement.innerHTML = `
            <p><strong>translation:</strong></p>
            <p>${data.translated_text}</p>
        `;
    } catch (err) {
        console.error(err);
        alert("failed to translate.");
    }
}


diaryForm.addEventListener("submit", async (e) => {
    e.preventDefault();

    const title = titleInput.value.trim();
    const content = contentInput.value.trim();

    if (!title || !content) {
        alert("Please enter title and content.");
        return;
    }

    try {
        const res = await fetch(`${API_BASE}/api/diaries`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                title: title,
                content: content
            })
        });

        if (!res.ok) {
            throw new Error("failed to create diary");
        }

        titleInput.value = "";
        contentInput.value = "";

        await loadDiaries();
    } catch (err) {
        console.error(err);
        alert("failed to post diary.");
    }
});

reloadBtn.addEventListener("click", (e) => {
    e.preventDefault();
    loadDiaries();
});

loadDiaries();