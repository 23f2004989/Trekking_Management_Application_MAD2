<template>
    <div class="dashboard-bg">
        <div style="position: absolute; top: 40%; left: 50%; transform: translate(-50%, -50%);">
            <a :href="`/login`">
                <button type="button" class="btn btn-success px-5 py-3" 
                        style="font-size: 1.3rem; font-weight: bold;">
                    Welcome to the Trekking world!
                </button>
            </a>
        </div>
    </div>
</template>

<script>
export default {
    name: 'home'
}
</script>