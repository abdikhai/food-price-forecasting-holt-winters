// Bar Chart Example
document.addEventListener("DOMContentLoaded", function () {
  const ctx = document.getElementById("myBarChart");
  if (!ctx) return;

  new Chart(ctx, {
    type: "bar",
    data: {
      labels: [
        "Jan",
        "Feb",
        "Mar",
        "Apr",
        "May",
        "Jun",
        "Jul",
        "Aug",
        "Sep",
        "Oct",
      ],
      datasets: [
        {
          label: "Penjualan",
          backgroundColor: "rgba(2,117,216,1)",
          borderColor: "rgba(2,117,216,1)",
          data: [
            4215, 5312, 6251, 7841, 9821, 14984, 11542, 12350, 11000, 13000,
          ],
        },
      ],
    },
    options: {
      scales: {
        x: {
          grid: {
            display: false,
          },
        },
        y: {
          min: 0,
          max: 16000,
          ticks: {
            stepSize: 4000,
          },
        },
      },
      plugins: {
        legend: {
          display: false,
        },
      },
    },
  });
});
