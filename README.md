# MeowLens Ears API (host tĩnh, miễn phí)

20 mẫu tai mèo (PNG trong suốt 800x400, đối xứng, căn giữa, đáy tai sát đáy ảnh).
"API" thực chất là file `docs/ears.json` + ảnh, host miễn phí bằng GitHub Pages.

```
docs/
  ears.json        <- app gọi file này (danh sách mẫu)
  ears/*.png       <- ảnh đầy đủ
  thumbs/*.png     <- ảnh nhỏ cho màn hình chọn (tự sinh)
```

## 1. Deploy lên GitHub Pages (một lần)
1. Tạo repo **public** trên GitHub, ví dụ `meowlens-ears`.
2. Chạy lệnh (thay USER và REPO bằng tên GitHub và tên repo của bạn):
       pip install pillow
       python build_static.py https://USER.github.io/REPO
   rồi đẩy toàn bộ thư mục này lên repo (git add/commit/push).
3. Repo > Settings > Pages > Source: **Deploy from a branch**, chọn nhánh `main`, thư mục **/docs**, Save.
4. Chờ 1-2 phút rồi mở `https://USER.github.io/REPO/ears.json` để kiểm tra.

## 2. Thêm ảnh mới
1. Bỏ file PNG vào `docs/ears/` (nên 800x400 hoặc tỉ lệ 2:1, nền trong suốt, tai đối xứng và căn giữa, đáy tai sát đáy ảnh).
2. Chạy lại: `python build_static.py https://USER.github.io/REPO`
   (script tự sinh thumbnail, cập nhật `ears.json`, và cảnh báo nếu ảnh sai tỉ lệ hoặc thiếu nền trong suốt).
3. `git add . && git commit -m "add ears" && git push` là app thấy ảnh mới, không cần build lại app.

Muốn đặt tên đẹp hoặc gắn tag cho ảnh mới: thêm một mục vào `ears_meta.json`, khóa theo tên file:
    {"id": "my_ear", "name": "Tai của tôi", "tags": ["custom"], "file": "my_ear.png"}
Không khai báo thì tên tự lấy từ tên file.

## 3. Định dạng ears.json
    { "count": 20, "ears": [ { "id", "name", "tags", "file", "width", "height", "imageUrl", "thumbUrl" } ] }

## 4. Code Android (không cần thư viện ngoài)
`AndroidManifest.xml` cần `<uses-permission android:name="android.permission.INTERNET" />`
(GitHub Pages dùng https nên không cần `usesCleartextTraffic`).

```kotlin
package com.example.meowlens.data.remote

import android.graphics.Bitmap
import android.graphics.BitmapFactory
import org.json.JSONObject
import java.net.URL

data class EarItem(
    val id: String, val name: String, val tags: List<String>,
    val imageUrl: String, val thumbUrl: String
)

object EarsApi {
    // đổi thành địa chỉ GitHub Pages của bạn
    const val BASE_URL = "https://USER.github.io/REPO"

    // Gọi trong Dispatchers.IO
    fun fetchEars(tag: String? = null): List<EarItem> {
        val arr = JSONObject(URL("$BASE_URL/ears.json").readText()).getJSONArray("ears")
        val all = List(arr.length()) { i ->
            val o = arr.getJSONObject(i)
            val t = o.getJSONArray("tags")
            EarItem(
                id = o.getString("id"), name = o.getString("name"),
                tags = List(t.length()) { t.getString(it) },
                imageUrl = o.getString("imageUrl"), thumbUrl = o.getString("thumbUrl")
            )
        }
        return if (tag == null) all else all.filter { tag in it.tags }   // lọc tag ở phía app
    }

    fun downloadBitmap(url: String): Bitmap =
        URL(url).openStream().use { BitmapFactory.decodeStream(it) }
}
```

Dùng trong `HomeScreen` (thay cho `ImageBitmap.imageResource(...)`):
```kotlin
var ears by remember { mutableStateOf<ImageBitmap?>(null) }
LaunchedEffect(Unit) {
    ears = withContext(Dispatchers.IO) {
        val first = EarsApi.fetchEars().first()
        EarsApi.downloadBitmap(first.imageUrl).asImageBitmap()
    }
}
```
Trong `Canvas`, thêm `val ears = ears ?: return@Canvas` ở đầu rồi vẽ như cũ.
Màn hình chọn tai: lưới `thumbUrl`, bấm vào thì tải `imageUrl`.

## Phụ: chạy thử trên máy
`python server.py` mở `http://localhost:8000/api/ears` (bản server cũ, chỉ để thử nhanh, không cần cho GitHub Pages).
Tạo lại 20 ảnh gốc: `python generate_ears.py` (ghi vào `docs/ears`).
