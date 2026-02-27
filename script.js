const form = document.getElementById("form");

form.addEventListener("submit", async (e) => {
  e.preventDefault();

  const data = {
    skill: skill.value,
    level: level.value,
    semesters: semesters.value,
    weekly_hours: weekly_hours.value,
    industry: industry.value
  };

  const res = await fetch("/api/generate", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data)
  });

  const output = await res.json();

  window.location.href = "/preview/" + output.id;
});