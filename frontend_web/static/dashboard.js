let roomStatusChart = null;
let energyFloorChart = null;
let energyPageFloorChart = null;
let temperatureChart = null;
let roomOccupancyChart = null;

// Theme management (Forced Light Mode for Luxury White & Gold theme)
function initTheme() {
    document.documentElement.classList.remove('dark');
    localStorage.setItem('theme', 'light');
}

function toggleTheme() {
    const isDark = document.documentElement.classList.toggle('dark');
    localStorage.setItem('theme', isDark ? 'dark' : 'light');
    
    if (isDark) {
        document.getElementById('theme-btn-sun')?.classList.remove('hidden');
        document.getElementById('theme-btn-moon')?.classList.add('hidden');
    } else {
        document.getElementById('theme-btn-sun')?.classList.add('hidden');
        document.getElementById('theme-btn-moon')?.classList.remove('hidden');
    }
    
    // Trigger charts update if they exist
    updateChartThemeStyles();
}

function updateChartThemeStyles() {
    const isDark = document.documentElement.classList.contains('dark');
    const gridColor = isDark ? '#334155' : '#f1f5f9';
    const textColor = isDark ? '#94a3b8' : '#64748b';
    
    const charts = [roomStatusChart, energyFloorChart, energyPageFloorChart, temperatureChart, roomOccupancyChart];
    
    charts.forEach(chart => {
        if (!chart) return;
        
        if (chart.options.scales) {
            Object.keys(chart.options.scales).forEach(scaleKey => {
                const scale = chart.options.scales[scaleKey];
                if (scale.grid) scale.grid.color = gridColor;
                if (scale.ticks) scale.ticks.color = textColor;
            });
        }
        
        if (chart.options.plugins && chart.options.plugins.legend && chart.options.plugins.legend.labels) {
            chart.options.plugins.legend.labels.color = textColor;
        }
        
        chart.update();
    });
}

async function apiGet(url) {
    const response = await fetch(url, { credentials: "same-origin" });
    return await response.json();
}

async function apiPost(url, data = {}) {
    const response = await fetch(url, {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        credentials: "same-origin",
        body: JSON.stringify(data)
    });

    return await response.json();
}

function getRole() {
    return window.CURRENT_USER?.role || "Guest";
}

function safeText(value, fallback = "N/A") {
    if (value === null || value === undefined || value === "") return fallback;
    return value;
}

function money(value) {
    const number = Number(value || 0);
    return `$${number.toFixed(0)}`;
}

function setLoading(containerId, text = "Loading...") {
    const container = document.getElementById(containerId);
    if (container) {
        container.innerHTML = `<div class="loading-card">${text}</div>`;
    }
}

function showPage(pageName) {
    document.querySelectorAll(".page-section").forEach(section => {
        section.classList.add("hidden");
    });

    const target = document.querySelector(`#page-${pageName}`);
    if (!target) {
        console.error(`Missing page section: page-${pageName}`);
        return;
    }

    target.classList.remove("hidden");

    const titles = {
        overview: "Dashboard Overview",
        rooms: "Rooms",
        roomDetail: "Room Detail",
        booking: "Booking",
        energy: "Energy Monitoring",
        alerts: "System Alerts"
    };

    document.getElementById("pageTitle").textContent = titles[pageName] || "Dashboard";

    document.querySelectorAll(".nav-btn").forEach(btn => {
        btn.classList.remove("active");
    });

    const navMap = {
        overview: 0,
        rooms: 1,
        roomDetail: 2,
        booking: 3,
        energy: 4,
        alerts: 5
    };

    const navButtons = document.querySelectorAll(".nav-btn");
    if (navButtons[navMap[pageName]]) {
        navButtons[navMap[pageName]].classList.add("active");
    }

    if (pageName === "overview") loadOverview();
    if (pageName === "rooms") loadRoomsByFloor();
    if (pageName === "roomDetail") loadRoomDetailPage();
    if (pageName === "booking") loadBookingPage();
    if (pageName === "energy") loadEnergyPage();
    if (pageName === "alerts") loadAlerts();
}

// =========================================================
// Role UI
// =========================================================

function applyRoleUI() {
    const role = getRole();
    const navButtons = document.querySelectorAll(".nav-btn");

    if (role === "Admin") {
        return;
    }

    if (role === "Staff") {
        navButtons[0]?.classList.add("hidden"); // Overview
        navButtons[3]?.classList.add("hidden"); // Booking
        navButtons[4]?.classList.add("hidden"); // Energy
        return;
    }

    if (role === "Guest") {
        navButtons[0]?.classList.add("hidden"); // Overview
        navButtons[1]?.classList.add("hidden"); // Rooms
        navButtons[2]?.classList.add("hidden"); // Room Detail / IoT controls
        navButtons[4]?.classList.add("hidden"); // Energy
        navButtons[5]?.classList.add("hidden"); // Alerts
    }
}

// =========================================================
// Overview - Admin
// =========================================================

async function loadOverview() {
    await loadDashboardSummary();
    await loadOverviewCharts();
    await loadRecentActivity();
}

async function loadDashboardSummary() {
    const result = await apiGet("/api/dashboard/summary");

    if (!result.success) {
        console.error(result.message);
        return;
    }

    const data = result.data;

    const formatVND = (value) => {
        return new Intl.NumberFormat('vi-VN', { style: 'currency', currency: 'VND' })
            .format(value)
            .replace('VND', 'đ')
            .replace('₫', 'đ')
            .trim();
    };

    document.getElementById("statRevenue").textContent = formatVND(data.total_revenue || 0);
    document.getElementById("statElectricCost").textContent = formatVND(data.total_electric_cost || 0);
    
    const alertCount = data.active_alerts || 0;
    document.getElementById("statActiveAlerts").textContent = `${alertCount} issue${alertCount !== 1 ? 's' : ''}`;
    
    // Toggle active alert badge in header
    const badge = document.getElementById("activeAlertBadge");
    if (badge) {
        if (alertCount > 0) {
            badge.classList.remove("hidden");
        } else {
            badge.classList.add("hidden");
        }
    }

    // Set endpoint counts
    const activeEndpointsEl = document.getElementById("endpointActiveCount");
    if (activeEndpointsEl) activeEndpointsEl.textContent = data.active_endpoints || 0;

    const idleEndpointsEl = document.getElementById("endpointIdleCount");
    if (idleEndpointsEl) idleEndpointsEl.textContent = data.idle_endpoints || 0;

    // System security card check
    const alertsSummaryContainer = document.getElementById("dashboardAlertsSummary");
    if (alertsSummaryContainer) {
        if (alertCount === 0) {
            alertsSummaryContainer.innerHTML = `
                <div class="flex items-center gap-2 text-green-600 dark:text-green-400 font-bold">
                    <svg class="w-5 h-5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z"></path>
                    </svg>
                    <span>System is secure. No active alerts.</span>
                </div>
            `;
        } else {
            alertsSummaryContainer.innerHTML = `
                <div class="flex items-center gap-2 text-red-600 dark:text-red-400 font-bold">
                    <svg class="w-5 h-5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"></path>
                    </svg>
                    <span>Attention: ${alertCount} active system alert${alertCount !== 1 ? 's' : ''}!</span>
                </div>
            `;
        }
    }
}

async function loadOverviewCharts() {
    const summaryResult = await apiGet("/api/dashboard/summary");
    const energyResult = await apiGet("/api/dashboard/energy-by-floor");
    const roomsResult = await apiGet("/api/rooms");

    const isDark = document.documentElement.classList.contains('dark');
    const gridColor = isDark ? '#334155' : '#f1f5f9';
    const textColor = isDark ? '#94a3b8' : '#64748b';

    if (summaryResult.success) {
        const data = summaryResult.data;

        const labels = ["Available", "Occupied", "Cleaning", "Maintenance"];
        const values = [
            data.available_rooms,
            data.occupied_rooms,
            data.cleaning_rooms,
            data.maintenance_rooms
        ];

        // Update custom HTML legend elements
        const legendOccupied = document.getElementById("legend-occupied");
        if (legendOccupied) legendOccupied.textContent = data.occupied_rooms;
        const legendAvailable = document.getElementById("legend-available");
        if (legendAvailable) legendAvailable.textContent = data.available_rooms;
        const legendCleaning = document.getElementById("legend-cleaning");
        if (legendCleaning) legendCleaning.textContent = data.cleaning_rooms;
        const legendMaintenance = document.getElementById("legend-maintenance");
        if (legendMaintenance) legendMaintenance.textContent = data.maintenance_rooms;

        const ctx = document.getElementById("roomStatusChart");
        if (ctx) {
            if (roomStatusChart) roomStatusChart.destroy();

            roomStatusChart = new Chart(ctx, {
                type: "doughnut",
                data: {
                    labels,
                    datasets: [{
                        data: values,
                        backgroundColor: [
                            "#22c55e", // Available - green
                            "#f97316", // Occupied - orange
                            "#3b82f6", // Cleaning - blue
                            "#ef4444"  // Maintenance - red
                        ],
                        borderWidth: isDark ? 2 : 1,
                        borderColor: isDark ? "#1e293b" : "#ffffff"
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    cutout: "75%",
                    plugins: {
                        legend: {
                            display: false
                        }
                    }
                }
            });
        }
    }

    if (energyResult.success) {
        const labels = energyResult.data.map(item => `Floor ${item.FloorNumber}`);
        const values = energyResult.data.map(item => Number(item.TotalEnergyWh || 0).toFixed(4));

        const canvas = document.getElementById("energyFloorChart");
        if (canvas) {
            const ctx = canvas.getContext("2d");
            
            // Create gradient
            const gradient = ctx.createLinearGradient(0, 0, 0, 200);
            gradient.addColorStop(0, 'rgba(249, 115, 22, 0.35)'); // Orange matching mockup
            gradient.addColorStop(1, 'rgba(249, 115, 22, 0.00)');

            if (energyFloorChart) energyFloorChart.destroy();

            energyFloorChart = new Chart(ctx, {
                type: "line",
                data: {
                    labels,
                    datasets: [{
                        label: "Energy (Wh)",
                        data: values,
                        borderColor: "#f97316",
                        borderWidth: 3,
                        backgroundColor: gradient,
                        fill: true,
                        tension: 0.4,
                        pointBackgroundColor: "#f97316",
                        pointHoverRadius: 6
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            display: false
                        }
                    },
                    scales: {
                        x: {
                            grid: {
                                color: gridColor
                            },
                            ticks: {
                                color: textColor
                            }
                        },
                        y: {
                            grid: {
                                color: gridColor
                            },
                            ticks: {
                                color: textColor
                            }
                        }
                    }
                }
            });
        }
    }

    // Room Occupancy by Type Bar Chart
    if (roomsResult.success) {
        const rooms = roomsResult.data;
        const stats = {};
        
        rooms.forEach(room => {
            const type = room.RoomType || "Standard";
            if (!stats[type]) {
                stats[type] = { occupied: 0, total: 0 };
            }
            stats[type].total++;
            if (room.Status === "Occupied") {
                stats[type].occupied++;
            }
        });

        const labels = Object.keys(stats);
        const occupiedValues = labels.map(type => stats[type].occupied);
        const totalValues = labels.map(type => stats[type].total);

        const ctx = document.getElementById("roomOccupancyChart");
        if (ctx) {
            if (roomOccupancyChart) roomOccupancyChart.destroy();

            roomOccupancyChart = new Chart(ctx, {
                type: "bar",
                data: {
                    labels,
                    datasets: [
                        {
                            label: "Occupied Rooms",
                            data: occupiedValues,
                            backgroundColor: "#3b82f6", // Blue
                            borderRadius: 6
                        },
                        {
                            label: "Total Rooms",
                            data: totalValues,
                            backgroundColor: isDark ? "#475569" : "#e2e8f0", // Slate gray / Light gray
                            borderRadius: 6
                        }
                    ]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    indexAxis: 'y', // Horizontal bars
                    plugins: {
                        legend: {
                            labels: {
                                color: textColor
                            }
                        }
                    },
                    scales: {
                        x: {
                            grid: {
                                color: gridColor
                            },
                            ticks: {
                                color: textColor
                            }
                        },
                        y: {
                            grid: {
                                display: false
                            },
                            ticks: {
                                color: textColor
                            }
                        }
                    }
                }
            });
        }
    }
}

async function loadRecentActivity() {
    const result = await apiGet("/api/dashboard/recent-activity");
    const container = document.getElementById("recentActivity");

    if (!container) return;

    if (!result.success) {
        container.innerHTML = `<p class="text-red-600">${result.message}</p>`;
        return;
    }

    if (!result.data || result.data.length === 0) {
        container.innerHTML = `<p class="text-slate-500">No recent activity.</p>`;
        return;
    }

    container.innerHTML = "";

    result.data.forEach(item => {
        const div = document.createElement("div");
        div.className = "border dark:border-slate-800 rounded-xl p-3 bg-slate-50 dark:bg-slate-800/40 flex justify-between gap-4 text-slate-800 dark:text-slate-100 shadow-sm";

        div.innerHTML = `
            <div>
                <p class="font-semibold text-slate-900 dark:text-white">
                    ${activityIcon(item.ActivityType)} Room ${item.RoomNumber || "N/A"} - ${item.DeviceType}
                </p>
                <p class="text-sm text-slate-600 dark:text-slate-400 mt-0.5">${item.Detail}</p>
            </div>
            <p class="text-xs text-slate-400 dark:text-slate-500 whitespace-nowrap mt-1">${item.Timestamp}</p>
        `;

        container.appendChild(div);
    });
}

function activityIcon(type) {
    if (type === "sensor") return "📡";
    if (type === "actuator") return "⚙️";
    if (type === "alert") return "🚨";
    return "•";
}

// =========================================================
// Rooms - Admin + Staff
// =========================================================

let currentSelectedFloor = null;

async function loadRoomsByFloor() {
    const result = await apiGet("/api/dashboard/rooms-by-floor");
    const floorSelector = document.getElementById("floorSelector");
    
    if (!floorSelector) return;

    if (!result.success) {
        floorSelector.innerHTML = `<p class="text-red-600">${result.message}</p>`;
        return;
    }

    // Save to window variable
    window.ROOMS_BY_FLOOR_DATA = result.data;

    // Reset floor selector
    floorSelector.innerHTML = "";

    let totalAvailable = 0;
    let totalOccupied = 0;
    let totalCleaning = 0;
    let totalMaintenance = 0;

    result.data.forEach(floor => {
        const available = floor.Rooms.filter(r => r.Status === 'Available').length;
        const occupied = floor.Rooms.filter(r => r.Status === 'Occupied').length;
        const cleaning = floor.Rooms.filter(r => r.Status === 'Cleaning').length;
        const maintenance = floor.Rooms.filter(r => r.Status === 'Maintenance').length;

        totalAvailable += available;
        totalOccupied += occupied;
        totalCleaning += cleaning;
        totalMaintenance += maintenance;

        floorSelector.innerHTML += `
            <button onclick="selectFloor(${floor.FloorNumber})" id="floor-card-${floor.FloorNumber}"
                class="floor-card flex flex-col items-center justify-center p-4 bg-slate-50 border border-slate-200/80 rounded-2xl hover:shadow-md hover:border-amber-300 hover:bg-amber-50/20 transition-all duration-300 text-center w-full">
                <span class="text-[10px] text-slate-400 font-extrabold uppercase tracking-widest">Tầng</span>
                <span class="text-2xl font-black text-slate-900 mt-0.5">${floor.FloorNumber}</span>
                <div class="flex gap-2 text-[10px] font-bold mt-2 pt-2 border-t border-slate-100/80 w-full justify-center">
                    <span class="text-green-600">${available} Trống</span>
                    <span class="text-amber-600">${occupied} Bận</span>
                </div>
            </button>
        `;
    });

    // Update right sidebar status summary
    const elAvail = document.getElementById("roomsPage-available");
    if (elAvail) elAvail.textContent = totalAvailable;
    const elOcc = document.getElementById("roomsPage-occupied");
    if (elOcc) elOcc.textContent = totalOccupied;
    const elClean = document.getElementById("roomsPage-cleaning");
    if (elClean) elClean.textContent = totalCleaning;
    const elMaint = document.getElementById("roomsPage-maintenance");
    if (elMaint) elMaint.textContent = totalMaintenance;

    // If there was a previously selected floor, re-select it
    if (currentSelectedFloor) {
        if (result.data.some(f => f.FloorNumber === currentSelectedFloor)) {
            selectFloor(currentSelectedFloor);
        } else {
            resetFloorSelection();
        }
    } else {
        resetFloorSelection();
    }
}

function selectFloor(floorNumber) {
    currentSelectedFloor = floorNumber;

    // 1. Highlight the active card
    document.querySelectorAll(".floor-card").forEach(card => {
        card.classList.remove(
            "border-amber-500", "bg-amber-50/40", "ring-2", "ring-amber-500/10"
        );
        card.classList.add("border-slate-200/80", "bg-slate-50");
    });

    const activeCard = document.getElementById(`floor-card-${floorNumber}`);
    if (activeCard) {
        activeCard.classList.remove("border-slate-200/80", "bg-slate-50");
        activeCard.classList.add(
            "border-amber-500", "bg-amber-50/40", "ring-2", "ring-amber-500/10"
        );
    }

    // 2. Hide placeholder
    const placeholder = document.getElementById("floorSelectPlaceholder");
    if (placeholder) {
        placeholder.classList.add("opacity-0", "pointer-events-none", "h-0", "py-0", "overflow-hidden");
    }

    // 3. Render rooms for selected floor with animation
    const container = document.getElementById("selectedFloorContainer");
    const titleEl = document.getElementById("selectedFloorTitle");
    const statsEl = document.getElementById("selectedFloorStats");
    const roomsEl = document.getElementById("selectedFloorRooms");

    if (!container || !roomsEl) return;

    // Fade out first
    container.classList.remove("opacity-100", "translate-y-0");
    container.classList.add("opacity-0", "translate-y-4");

    setTimeout(() => {
        const floorData = window.ROOMS_BY_FLOOR_DATA.find(f => f.FloorNumber === floorNumber);
        if (!floorData) return;

        if (titleEl) titleEl.textContent = `Danh sách phòng Tầng ${floorData.FloorNumber}`;
        if (statsEl) statsEl.textContent = `${floorData.Rooms.length} phòng`;

        let roomsHtml = "";
        floorData.Rooms.forEach(room => {
            let statusVi = room.Status;
            if (room.Status === "Available") statusVi = "Còn trống";
            else if (room.Status === "Occupied") statusVi = "Đang bận";
            else if (room.Status === "Cleaning") statusVi = "Đang dọn";
            else if (room.Status === "Maintenance") statusVi = "Bảo trì";

            roomsHtml += `
                <button onclick="openRoomDetail('${room.RoomNumber}')"
                    class="room-card ${roomStatusClass(room.Status)} transition hover:scale-105 duration-200">
                    <span class="font-black text-lg tracking-tight">${room.RoomNumber}</span>
                    <span class="text-[10px] font-bold uppercase tracking-wider opacity-80">${statusVi}</span>
                </button>
            `;
        });

        roomsEl.innerHTML = roomsHtml;

        // Fade in
        container.classList.remove("opacity-0", "translate-y-4");
        container.classList.add("opacity-100", "translate-y-0");
    }, 200);
}

function resetFloorSelection() {
    currentSelectedFloor = null;
    const placeholder = document.getElementById("floorSelectPlaceholder");
    if (placeholder) {
        placeholder.classList.remove("opacity-0", "pointer-events-none", "h-0", "py-0", "overflow-hidden");
    }
    const container = document.getElementById("selectedFloorContainer");
    if (container) {
        container.classList.remove("opacity-100", "translate-y-0");
        container.classList.add("opacity-0", "translate-y-4");
    }
}

function roomStatusClass(status) {
    if (status === "Available") return "bg-green-50 dark:bg-green-950/20 border-green-300 dark:border-green-800/50 text-green-700 dark:text-green-400";
    if (status === "Occupied") return "bg-blue-50 dark:bg-blue-950/20 border-blue-300 dark:border-blue-800/50 text-blue-700 dark:text-blue-400";
    if (status === "Cleaning") return "bg-orange-50 dark:bg-orange-950/20 border-orange-300 dark:border-orange-800/50 text-orange-700 dark:text-orange-400";
    if (status === "Maintenance") return "bg-red-50 dark:bg-red-950/20 border-red-300 dark:border-red-800/50 text-red-700 dark:text-red-400";
    return "bg-slate-50 dark:bg-slate-800/40 border-slate-300 dark:border-slate-700 text-slate-750 dark:text-slate-300";
}

function openRoomDetail(roomNumber) {
    const select = document.getElementById("roomSelect");
    if (select) select.value = roomNumber;
    showPage("roomDetail");
}

// =========================================================
// Room Detail - Admin + Staff
// =========================================================

async function loadRoomOptions() {
    const result = await apiGet("/api/rooms");
    const select = document.getElementById("roomSelect");

    if (!select || !result.success) return;

    select.innerHTML = "";

    result.data.forEach(room => {
        const option = document.createElement("option");
        option.value = room.RoomNumber;
        option.textContent = `Room ${room.RoomNumber} - ${room.Status}`;
        select.appendChild(option);
    });

    if (result.data.length > 0) {
        select.value = result.data[0].RoomNumber;
    }
}

function getSelectedRoom() {
    return document.getElementById("roomSelect")?.value || "101";
}

async function loadRoomDetailPage() {
    await loadRoomInfo();
    await loadLatestSensors();
    await loadActuators();
    await loadTemperatureChart();
    await loadSensorSummary();
}

async function loadRoomInfo() {
    const room = getSelectedRoom();
    const result = await apiGet(`/api/rooms/${room}`);
    const container = document.getElementById("roomInfo");

    if (!container) return;

    if (!result.success) {
        container.innerHTML = `<p class="text-red-600">${result.message}</p>`;
        return;
    }

    const data = result.data;
    const physicalText = data.RoomNumber === "101" ? "Physical Prototype" : "Virtual Simulated Room";

    container.innerHTML = `
        <img src="${data.ImageUrl || "https://images.unsplash.com/photo-1566073771259-6a8506099945?w=1200"}"
             class="w-full h-48 object-cover rounded-2xl mb-4"
             onerror="this.src='https://images.unsplash.com/photo-1566073771259-6a8506099945?w=1200'">

        <div class="space-y-2">
            <p><span class="font-semibold">Room:</span> ${data.RoomNumber}</p>
            <p><span class="font-semibold">Floor:</span> ${data.FloorNumber}</p>
            <p><span class="font-semibold">Status:</span> ${data.Status}</p>
            <p><span class="font-semibold">Type:</span> ${data.RoomType}</p>
            <p><span class="font-semibold">Price:</span> ${money(data.PricePerNight)}/night</p>
            <p><span class="font-semibold">Capacity:</span> ${safeText(data.Capacity)} guests</p>
            <p><span class="font-semibold">Amenities:</span> ${safeText(data.Amenities)}</p>
            <p><span class="font-semibold">Room Mode:</span> ${physicalText}</p>
            <p><span class="font-semibold">Sensors:</span> ${data.sensors.length}</p>
            <p><span class="font-semibold">Actuators:</span> ${data.actuators.length}</p>
        </div>
    `;
}

async function loadLatestSensors() {
    const room = getSelectedRoom();
    const result = await apiGet(`/api/sensors/latest?room=${room}`);
    const container = document.getElementById("sensorCards");

    if (!container) return;

    if (!result.success) {
        container.innerHTML = `<p class="text-red-600">${result.message}</p>`;
        return;
    }

    if (!result.data || result.data.length === 0) {
        container.innerHTML = `<p class="text-slate-500">No sensor readings yet.</p>`;
        return;
    }

    container.innerHTML = "";

    result.data.forEach(sensor => {
        const card = document.createElement("div");
        card.className = "border dark:border-slate-800 rounded-2xl p-4 bg-slate-50 dark:bg-slate-800/40 text-slate-800 dark:text-slate-100 shadow-sm";

        card.innerHTML = `
            <div class="flex justify-between items-start">
                <div>
                    <p class="text-sm text-slate-500 dark:text-slate-400">${sensorDisplayName(sensor.SensorType)}</p>
                    <p class="text-2xl font-black mt-1 text-slate-900 dark:text-white">${sensor.Value} ${sensor.Unit}</p>
                </div>
                <div class="text-2xl">${sensorIcon(sensor.SensorType)}</div>
            </div>
            <p class="text-xs text-slate-400 dark:text-slate-500 mt-3">${sensor.Timestamp}</p>
        `;

        container.appendChild(card);
    });
}

function sensorDisplayName(type) {
    const names = {
        temperature: "Temperature",
        humidity: "Humidity",
        light: "Light Intensity",
        motion: "Motion",
        smoke: "Smoke",
        door: "Door"
    };

    return names[type] || type;
}

function sensorIcon(type) {
    const icons = {
        temperature: "🌡️",
        humidity: "💧",
        light: "💡",
        motion: "🚶",
        smoke: "🔥",
        door: "🚪"
    };

    return icons[type] || "📡";
}

async function loadActuators() {
    const room = getSelectedRoom();
    const result = await apiGet(`/api/actuators/status?room=${room}`);
    const container = document.getElementById("actuatorControls");
    const role = getRole();

    if (!container) return;

    if (!result.success) {
        container.innerHTML = `<p class="text-red-600">${result.message}</p>`;
        return;
    }

    container.innerHTML = "";

    result.data.forEach(actuator => {
        const isActive = ["ON", "OPEN", "UNLOCK"].includes(actuator.CurrentStatus);

        let buttons = "";

        if (actuator.ActuatorType === "smart_lock") {
            if (role === "Admin") {
                buttons = `
                    <button onclick="controlActuator('${actuator.ActuatorType}', 'LOCK')"
                        class="px-3 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700">Lock</button>
                    <button onclick="controlActuator('${actuator.ActuatorType}', 'UNLOCK')"
                        class="px-3 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700">Unlock</button>
                `;
            } else {
                buttons = `<p class="text-sm text-slate-500 mt-4">Smart lock control is Admin only.</p>`;
            }
        } else {
            buttons = `
                <button onclick="controlActuator('${actuator.ActuatorType}', 'ON')"
                    class="px-3 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700">ON</button>
                <button onclick="controlActuator('${actuator.ActuatorType}', 'OFF')"
                    class="px-3 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700">OFF</button>
            `;
        }

        const div = document.createElement("div");
        div.className = "border dark:border-slate-800 rounded-2xl p-4 bg-slate-50 dark:bg-slate-800/40 text-slate-800 dark:text-slate-100 shadow-sm";

        div.innerHTML = `
            <h4 class="font-black text-slate-900 dark:text-white">${actuatorDisplayName(actuator.ActuatorType)}</h4>
            <p class="text-sm text-slate-500 dark:text-slate-400 mt-1">Type: ${actuator.ActuatorType}</p>
            <p class="text-sm text-slate-500 dark:text-slate-400">Power: ${actuator.PowerRating} W</p>
            <p class="text-sm mt-2 text-slate-700 dark:text-slate-300">
                Status:
                <span class="font-black ${isActive ? "text-green-600 dark:text-green-400" : "text-red-600 dark:text-red-400"}">
                    ${actuator.CurrentStatus}
                </span>
            </p>
            <div class="flex flex-wrap gap-2 mt-4">${buttons}</div>
        `;

        container.appendChild(div);
    });
}

function actuatorDisplayName(type) {
    const names = {
        led1: "Room Light LED",
        led2: "Alarm LED",
        ac: "Air Conditioner",
        smart_lock: "Smart Lock"
    };

    return names[type] || type;
}

async function controlActuator(actuatorType, command) {
    const room = getSelectedRoom();

    const result = await apiPost("/api/actuators/control", {
        room,
        actuator: actuatorType,
        command
    });

    if (!result.success) {
        alert(result.message);
        return;
    }

    await loadActuators();
}

async function loadTemperatureChart() {
    const room = getSelectedRoom();
    const result = await apiGet(`/api/sensors/history?room=${room}&type=temperature&limit=20`);

    if (!result.success) return;

    const readings = result.data.reverse();

    const labels = readings.map(item => item.Timestamp);
    const values = readings.map(item => item.Value);

    const ctx = document.getElementById("temperatureChart");
    if (!ctx) return;

    if (temperatureChart) temperatureChart.destroy();

    temperatureChart = new Chart(ctx, {
        type: "line",
        data: {
            labels,
            datasets: [{
                label: "Temperature (°C)",
                data: values,
                tension: 0.3
            }]
        },
        options: {
            responsive: true,
            scales: {
                x: {
                    ticks: {
                        maxTicksLimit: 5
                    }
                }
            }
        }
    });
}

async function loadSensorSummary() {
    const room = getSelectedRoom();
    const result = await apiGet(`/api/analysis/summary?room=${room}`);
    const container = document.getElementById("summaryTable");

    if (!container) return;

    if (!result.success) {
        container.innerHTML = `<p class="text-red-600">${result.message}</p>`;
        return;
    }

    if (!result.data || result.data.length === 0) {
        container.innerHTML = `<p class="text-slate-500">No summary yet.</p>`;
        return;
    }

    let html = `
        <table class="w-full table-soft">
            <thead>
                <tr>
                    <th>Sensor</th>
                    <th>Min</th>
                    <th>Max</th>
                    <th>Avg</th>
                    <th>Readings</th>
                </tr>
            </thead>
            <tbody>
    `;

    result.data.forEach(item => {
        html += `
            <tr>
                <td>${sensorDisplayName(item.SensorType)}</td>
                <td>${Number(item.MinValue).toFixed(2)}</td>
                <td>${Number(item.MaxValue).toFixed(2)}</td>
                <td>${Number(item.AvgValue).toFixed(2)}</td>
                <td>${item.TotalReadings}</td>
            </tr>
        `;
    });

    html += `</tbody></table>`;
    container.innerHTML = html;
}

// =========================================================
// Energy - Admin
// =========================================================

async function loadEnergyPage() {
    await loadEnergyPageChart();
    await loadTopEnergyRooms();
}

async function loadEnergyPageChart() {
    const result = await apiGet("/api/dashboard/energy-by-floor");

    if (!result.success) {
        alert(result.message);
        return;
    }

    const labels = result.data.map(item => `Floor ${item.FloorNumber}`);
    const values = result.data.map(item => Number(item.TotalEnergyWh || 0).toFixed(4));

    const ctx = document.getElementById("energyPageFloorChart");
    if (!ctx) return;

    if (energyPageFloorChart) energyPageFloorChart.destroy();

    energyPageFloorChart = new Chart(ctx, {
        type: "bar",
        data: {
            labels,
            datasets: [{
                label: "Energy (Wh)",
                data: values
            }]
        },
        options: {
            responsive: true
        }
    });
}

async function loadTopEnergyRooms() {
    const result = await apiGet("/api/dashboard/top-energy-rooms?limit=10");
    const container = document.getElementById("topEnergyRooms");

    if (!container) return;

    if (!result.success) {
        container.innerHTML = `<p class="text-red-600">${result.message}</p>`;
        return;
    }

    let html = `
        <table class="w-full table-soft">
            <thead>
                <tr>
                    <th>Rank</th>
                    <th>Room</th>
                    <th>Floor</th>
                    <th>Energy</th>
                </tr>
            </thead>
            <tbody>
    `;

    result.data.forEach((item, index) => {
        html += `
            <tr>
                <td>${index + 1}</td>
                <td class="font-semibold">Room ${item.RoomNumber}</td>
                <td>Floor ${item.FloorNumber}</td>
                <td>${Number(item.TotalEnergyWh || 0).toFixed(4)} Wh</td>
            </tr>
        `;
    });

    html += `</tbody></table>`;
    container.innerHTML = html;
}

// =========================================================
// Alerts - Admin + Staff
// =========================================================

async function loadAlerts() {
    const result = await apiGet("/api/alerts?limit=50");
    const container = document.getElementById("alertsList");
    const role = getRole();

    if (!container) return;

    if (!result.success) {
        container.innerHTML = `<p class="text-red-600">${result.message}</p>`;
        return;
    }

    if (!result.data || result.data.length === 0) {
        container.innerHTML = `<p class="text-slate-500">No alerts found.</p>`;
        return;
    }

    container.innerHTML = "";

    result.data.forEach(alertItem => {
        const div = document.createElement("div");
        div.className = `border rounded-2xl p-4 ${alertSeverityClass(alertItem.Severity)}`;

        let resolveButton = "";

        if (alertItem.IsResolved === 1) {
            resolveButton = `<span class="badge bg-green-100 dark:bg-green-950/40 text-green-700 dark:text-green-400">Resolved</span>`;
        } else if (role === "Admin") {
            resolveButton = `
                <button onclick="resolveAlert(${alertItem.AlertID})"
                    class="px-3 py-2 bg-slate-900 dark:bg-blue-600 text-white rounded-lg hover:bg-slate-700 dark:hover:bg-blue-700 text-xs font-bold">
                    Resolve
                </button>
            `;
        } else {
            resolveButton = `<span class="badge bg-orange-100 dark:bg-orange-950/40 text-orange-700 dark:text-orange-400">Pending</span>`;
        }

        div.innerHTML = `
            <div class="flex justify-between gap-4">
                <div>
                    <p class="font-black text-slate-900 dark:text-white">🚨 ${alertItem.AlertType} - ${alertItem.Severity}</p>
                    <p class="text-sm mt-1 text-slate-800 dark:text-slate-200">${alertItem.Message}</p>
                    <p class="text-xs mt-2 text-slate-500 dark:text-slate-400">
                        Room ${alertItem.RoomNumber || "N/A"} • Sensor: ${alertItem.SensorType || "N/A"} • ${alertItem.Timestamp}
                    </p>
                </div>
                <div>${resolveButton}</div>
            </div>
        `;

        container.appendChild(div);
    });
}

function alertSeverityClass(severity) {
    if (severity === "Critical") return "bg-red-50 dark:bg-red-950/20 border-red-300 dark:border-red-800/50 text-red-800 dark:text-red-400";
    if (severity === "High") return "bg-orange-50 dark:bg-orange-950/20 border-orange-300 dark:border-orange-800/50 text-orange-800 dark:text-orange-400";
    if (severity === "Medium") return "bg-yellow-50 dark:bg-yellow-950/20 border-yellow-300 dark:border-yellow-800/50 text-yellow-800 dark:text-yellow-400";
    return "bg-slate-50 dark:bg-slate-800/40 border-slate-300 dark:border-slate-700 text-slate-800 dark:text-slate-300";
}

async function resolveAlert(alertID) {
    const result = await apiPost(`/api/alerts/${alertID}/resolve`);

    if (!result.success) {
        alert(result.message);
        return;
    }

    await loadAlerts();
}

// =========================================================
// Booking - Guest + Admin
// =========================================================

async function loadBookingPage() {
    await loadRoomTypes();
    await loadMyBookings();
}

async function loadRoomTypes() {
    const result = await apiGet("/api/booking/room-types");
    const container = document.getElementById("bookingRooms");

    if (!container) {
        console.error("Missing #bookingRooms in index.html");
        return;
    }

    if (!result.success) {
        container.innerHTML = `
            <div class="bg-red-50 dark:bg-red-950/20 border border-red-300 dark:border-red-900/50 text-red-700 dark:text-red-400 rounded-xl p-4">
                ${result.message}
            </div>
        `;
        return;
    }

    if (!result.data || result.data.length === 0) {
        container.innerHTML = `
            <div class="bg-yellow-50 dark:bg-yellow-950/20 border border-yellow-300 dark:border-yellow-900/50 text-yellow-700 dark:text-yellow-400 rounded-xl p-4">
                No room types found. Run database/fix_room_types.py first.
            </div>
        `;
        return;
    }

    let html = "";

    result.data.forEach(roomType => {
        const roomName = roomType.RoomType || "Standard";
        const price = roomType.PricePerNight || 50;
        const capacity = roomType.Capacity || 2;
        const available = roomType.AvailableRooms || 0;
        const total = roomType.TotalRooms || 0;
        const amenities = roomType.Amenities || "Wi-Fi, Air Conditioner, Smart Room";
        const image = roomType.ImageUrl || "https://images.unsplash.com/photo-1566073771259-6a8506099945?w=1200";

        const disabled = Number(available) <= 0;
        const availabilityClass = disabled ? "bg-red-100 dark:bg-red-950/40 text-red-700 dark:text-red-400" : "bg-green-100 dark:bg-green-950/40 text-green-700 dark:text-green-400";

        html += `
            <div class="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-3xl overflow-hidden shadow-sm hover:shadow-xl transition duration-200 flex flex-col justify-between">
                <div>
                    <div class="relative">
                        <img src="${image}"
                             class="w-full h-60 object-cover"
                             onerror="this.src='https://images.unsplash.com/photo-1566073771259-6a8506099945?w=1200'">

                        <div class="absolute top-4 left-4 badge ${availabilityClass}">
                            ${disabled ? "Fully booked" : `${available} available`}
                        </div>
                    </div>

                    <div class="p-5 text-slate-800 dark:text-slate-100 pb-0">
                        <div class="flex items-start justify-between gap-4">
                            <div>
                                <h4 class="text-2xl font-black text-slate-900 dark:text-white">
                                    ${roomName} Room
                                </h4>

                                <p class="text-sm text-slate-500 dark:text-slate-400 mt-1">
                                    ${available} available / ${total} total rooms
                                </p>
                            </div>

                            <p class="text-2xl font-black text-green-700 dark:text-green-400">
                                ${money(price)}<span class="text-sm font-semibold text-slate-500 dark:text-slate-400">/night</span>
                            </p>
                        </div>

                        <div class="mt-4 space-y-2 text-sm text-slate-700 dark:text-slate-300">
                            <p>
                                <span class="font-semibold text-slate-900 dark:text-white">Capacity:</span>
                                ${capacity} guests
                            </p>

                            <p>
                                <span class="font-semibold text-slate-900 dark:text-white">Amenities:</span>
                                ${amenities}
                            </p>
                        </div>
                    </div>
                </div>

                <div class="p-5 pt-0">
                    <button onclick="openBookingModal('${roomName}', ${price}, '${image}')"
                        class="mt-5 w-full rounded-xl py-3 text-white font-bold transition
                        ${disabled ? "bg-slate-400 cursor-not-allowed" : "bg-slate-900 hover:bg-slate-800 dark:bg-blue-600 dark:hover:bg-blue-700"}"
                        ${disabled ? "disabled" : ""}>
                        ${disabled ? "Fully Booked" : "Book This Room Type"}
                    </button>
                </div>
            </div>
        `;
    });

    container.innerHTML = html;
}

function openBookingModal(roomType, price, imageUrl) {
    const modal = document.getElementById("bookingModal");
    const modalContent = document.getElementById("bookingModalContent");
    const imgEl = document.getElementById("modalRoomImg");
    const nameEl = document.getElementById("modalRoomName");
    const priceEl = document.getElementById("modalRoomPrice");
    const submitBtn = document.getElementById("modalSubmitBtn");

    if (!modal || !modalContent) return;

    if (imgEl) imgEl.src = imageUrl;
    if (nameEl) nameEl.textContent = `${roomType} Room`;
    if (priceEl) priceEl.textContent = `${money(price)} / night`;

    if (submitBtn) {
        submitBtn.onclick = () => bookRoomType(roomType);
    }

    // Set today as min date
    const checkinInput = document.getElementById("modalCheckIn");
    const checkoutInput = document.getElementById("modalCheckOut");
    const today = new Date().toISOString().split("T")[0];
    if (checkinInput) {
        checkinInput.min = today;
        checkinInput.value = "";
    }
    if (checkoutInput) {
        checkoutInput.min = today;
        checkoutInput.value = "";
    }

    // Reset details inputs
    document.getElementById("modalGuestName").value = "";
    document.getElementById("modalGuestEmail").value = "";
    document.getElementById("modalGuestPhone").value = "";
    document.getElementById("modalGuestNotes").value = "";

    // Show modal with transition classes
    modal.classList.remove("pointer-events-none", "opacity-0");
    modal.classList.add("opacity-100");
    modalContent.classList.remove("scale-95");
    modalContent.classList.add("scale-100");
}

function closeBookingModal() {
    const modal = document.getElementById("bookingModal");
    const modalContent = document.getElementById("bookingModalContent");

    if (!modal || !modalContent) return;

    // Hide modal with transition classes
    modal.classList.add("pointer-events-none", "opacity-0");
    modal.classList.remove("opacity-100");
    modalContent.classList.add("scale-95");
    modalContent.classList.remove("scale-100");
}

async function bookRoomType(roomType) {
    const checkIn = document.getElementById("modalCheckIn")?.value;
    const checkOut = document.getElementById("modalCheckOut")?.value;
    const fullName = document.getElementById("modalGuestName")?.value;
    const email = document.getElementById("modalGuestEmail")?.value;
    const phone = document.getElementById("modalGuestPhone")?.value;
    const notes = document.getElementById("modalGuestNotes")?.value;

    if (!checkIn || !checkOut) {
        alert("Please select check-in and check-out dates.");
        return;
    }

    if (checkOut <= checkIn) {
        alert("Check-out date must be after check-in date.");
        return;
    }

    if (!fullName || !email) {
        alert("Guest Full Name and Email are required to create a booking.");
        return;
    }

    const result = await apiPost("/api/booking/create-by-type", {
        room_type: roomType,
        check_in: checkIn,
        check_out: checkOut,
        full_name: fullName,
        email: email,
        phone: phone,
        notes: notes
    });

    if (!result.success) {
        alert(result.message);
        return;
    }

    alert(
        `Booking successful!\nRoom Type: ${result.data.room_type}\nAssigned Room: ${result.data.room_number}`
    );

    // Close modal
    closeBookingModal();

    await loadRoomTypes();
    await loadMyBookings();
    await loadRoomOptions();
}

async function loadMyBookings() {
    const result = await apiGet("/api/booking/my-bookings");
    const container = document.getElementById("myBookings");
    const role = getRole();

    if (!container) {
        console.error("Missing #myBookings in index.html");
        return;
    }

    if (!result.success) {
        container.innerHTML = `<p class="text-red-600">${result.message}</p>`;
        return;
    }

    if (!result.data || result.data.length === 0) {
        container.innerHTML = `<p class="text-slate-500">No bookings found.</p>`;
        return;
    }

    // Determine headers based on role
    let actionHeader = "";
    if (role === "Admin" || role === "Staff") {
        actionHeader = "<th>Actions</th>";
    }

    let html = `
        <table class="w-full table-soft">
            <thead>
                <tr>
                    <th>Booking ID</th>
                    <th>Guest</th>
                    <th>Room</th>
                    <th>Type</th>
                    <th>Price</th>
                    <th>Check-in</th>
                    <th>Check-out</th>
                    <th>Notes</th>
                    <th>Status</th>
                    ${actionHeader}
                </tr>
            </thead>
            <tbody>
    `;

    result.data.forEach(item => {
        let actionCol = "";
        if (role === "Admin" || role === "Staff") {
            let buttons = "";
            if (item.BookingStatus === "Active") {
                buttons += `
                    <button onclick="cancelBooking(${item.BookingID})" 
                        class="px-2.5 py-1.5 bg-amber-600 dark:bg-amber-700 text-white rounded-lg hover:bg-amber-700 text-xs font-bold transition shadow-sm mr-1">
                        Cancel
                    </button>
                `;
            }
            buttons += `
                <button onclick="deleteBooking(${item.BookingID})" 
                    class="px-2.5 py-1.5 bg-red-600 dark:bg-red-700 text-white rounded-lg hover:bg-red-700 text-xs font-bold transition shadow-sm">
                    Delete
                </button>
            `;
            actionCol = `
                <td>
                    <div class="flex gap-1 items-center">
                        ${buttons}
                    </div>
                </td>
            `;
        }

        html += `
            <tr>
                <td>${item.BookingID}</td>
                <td>${safeText(item.GuestName, window.CURRENT_USER.username)}</td>
                <td class="font-semibold">Room ${item.RoomNumber}</td>
                <td>${item.RoomType}</td>
                <td>${money(item.PricePerNight)}/night</td>
                <td>${item.CheckIn}</td>
                <td>${item.CheckOut}</td>
                <td class="max-w-xs truncate" title="${safeText(item.Notes, '')}">${safeText(item.Notes, '-')}</td>
                <td>
                    <span class="badge ${item.BookingStatus === "Active" ? "bg-green-100 text-green-700 dark:bg-green-950/40 dark:text-green-400" : "bg-slate-100 text-slate-700 dark:bg-slate-800/40 dark:text-slate-400"}">
                        ${item.BookingStatus}
                    </span>
                </td>
                ${actionCol}
            </tr>
        `;
    });

    html += `</tbody></table>`;
    container.innerHTML = html;
}

async function cancelBooking(bookingId) {
    if (!confirm("Are you sure you want to cancel this booking?")) {
        return;
    }

    const result = await apiPost(`/api/booking/${bookingId}/cancel`);

    if (!result.success) {
        alert(result.message);
        return;
    }

    alert("Booking cancelled successfully and room is set to Available.");
    
    // Refresh page/tables
    const role = getRole();
    const currentPage = document.querySelector(".page-section:not(.hidden)")?.id;
    if (currentPage === "page-overview" && role === "Admin") loadOverview();
    if (currentPage === "page-rooms") loadRoomsByFloor();
    if (currentPage === "page-booking") loadMyBookings();
    if (currentPage === "page-roomDetail") loadRoomDetailPage();
}

async function deleteBooking(bookingId) {
    if (!confirm("Are you sure you want to permanently delete this booking? This action cannot be undone.")) {
        return;
    }

    const result = await apiPost(`/api/booking/${bookingId}/delete`);

    if (!result.success) {
        alert(result.message);
        return;
    }

    alert("Booking deleted successfully.");
    
    // Refresh page/tables
    const role = getRole();
    const currentPage = document.querySelector(".page-section:not(.hidden)")?.id;
    if (currentPage === "page-overview" && role === "Admin") loadOverview();
    if (currentPage === "page-rooms") loadRoomsByFloor();
    if (currentPage === "page-booking") loadMyBookings();
    if (currentPage === "page-roomDetail") loadRoomDetailPage();
}

// =========================================================
async function init() {
    initTheme();
    applyRoleUI();

    if (getRole() !== "Guest") {
        await loadRoomOptions();
    }

    const role = getRole();

    if (role === "Admin") {
        showPage("overview");
    } else if (role === "Staff") {
        showPage("rooms");
    } else {
        showPage("booking");
    }

    setInterval(async () => {
        const currentPage = document.querySelector(".page-section:not(.hidden)")?.id;

        if (currentPage === "page-overview" && role === "Admin") {
            await loadOverview();
        }

        if (currentPage === "page-roomDetail" && role !== "Guest") {
            await loadRoomDetailPage();
        }

        if (currentPage === "page-booking") {
            await loadMyBookings();
        }

        if (currentPage === "page-alerts" && ["Admin", "Staff"].includes(role)) {
            await loadAlerts();
        }

        if (currentPage === "page-energy" && role === "Admin") {
            await loadEnergyPage();
        }
    }, 7000);
}

init();
