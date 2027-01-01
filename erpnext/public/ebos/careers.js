const form = document.querySelector("#career-application");
form?.addEventListener("submit", async (event) => {
	event.preventDefault();
	const button = form.querySelector('[type="submit"]');
	const status = document.querySelector("#career-status");
	button.disabled = true;
	status.textContent = "Sending your application…";
	try {
		const fields = new FormData(form);
		const file = fields.get("cv");
		if (!file || file.size > 5 * 1024 * 1024 || !file.name.toLowerCase().endsWith(".pdf")) throw new Error("Choose a PDF CV of no more than 5 MiB.");
		const content = await new Promise((resolve, reject) => {
			const reader = new FileReader();
			reader.onload = () => resolve(String(reader.result).split(",")[1]);
			reader.onerror = () => reject(new Error("The CV could not be read."));
			reader.readAsDataURL(file);
		});
		const response = await fetch("/api/method/erpnext.ebos.recruitment.apply", {
			method: "POST", credentials: "same-origin",
			headers: {"Content-Type": "application/json", "X-Frappe-CSRF-Token": document.querySelector('meta[name="csrf-token"]').content},
			body: JSON.stringify({job: fields.get("job"), applicant_name: fields.get("applicant_name"), email: fields.get("email"), filename: file.name, content, consent: fields.has("consent") ? 1 : 0, website: fields.get("website")})
		});
		if (!response.ok) throw new Error(response.status === 429 ? "Too many attempts. Please try again later." : "The application could not be accepted. Check the opening and your details, then try again.");
		const result = await response.json();
		status.textContent = result.message.message;
		form.reset();
	} catch (error) { status.textContent = error.message; }
	finally { button.disabled = false; }
});
