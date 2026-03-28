// // Set new default font family and font color to mimic Bootstrap's default styling
// Chart.defaults.global.defaultFontFamily =
//   '-apple-system,system-ui,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif';
// Chart.defaults.global.defaultFontColor = "#292b2c";

// const labelsData = JSON.parse(`{{ produk_terlaris_labels|tojson }}`);
// const chartData = JSON.parse("{{ produk_terlaris_data|tojson }}");

// const safeLabels = labelsData && labelsData.length > 0 ? labelsData : [];
// const safeData = chartData && chartData.length > 0 ? chartData : [];
// const maxData = safeData.length > 0 ? Math.max(...safeData) : 10; // Bar Chart Example

// var ctx = document.getElementById("myBarChart");
// var myLineChart = new Chart(ctx, {
//   type: "bar",
//   data: {
//     labels: safeLabels,
//     datasets: [
//       {
//         label: "Penjualan",
//         backgroundColor: "rgba(2,117,216,1)",
//         borderColor: "rgba(2,117,216,1)",
//         data: safeData,
//       },
//     ],
//   },
//   options: {
//     scales: {
//       xAxes: [
//         {
//           time: {
//             unit: "product",
//           },
//           gridLines: {
//             display: false,
//           },
//           ticks: {
//             maxTicksLimit: 10, // Menampilkan 10 produk terlaris
//           },
//         },
//       ],
//       yAxes: [
//         {
//           ticks: {
//             min: 0,
//             max: maxData,
//             maxTicksLimit: 5,
//           },
//           gridLines: {
//             display: true,
//           },
//         },
//       ],
//     },
//     legend: {
//       display: false,
//     },
//   },
// });
