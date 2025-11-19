## Prerequisites

需要安装 Selenium、ChromeDriver 和 Chrome 浏览器

### 1. 安装 Selenium

使用 pip 安装 Selenium Python 包：

```bash
# 在虚拟环境中安装
pip install selenium
```

### 2. 安装 Google Chrome 浏览器

#### Ubuntu/Debian:

```bash
# 下载 Chrome 的 GPG 密钥
wget -q -O - https://dl.google.com/linux/linux_signing_key.pub | sudo apt-key add -

# 添加 Chrome 仓库
sudo sh -c 'echo "deb [arch=amd64] http://dl.google.com/linux/chrome/deb/ stable main" >> /etc/apt/sources.list.d/google-chrome.list'

# 更新包列表并安装 Chrome
sudo apt update
sudo apt install -y google-chrome-stable
```

或者直接下载安装：

```bash
# 下载 Chrome .deb 包
wget https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb

# 安装
sudo dpkg -i google-chrome-stable_current_amd64.deb
sudo apt-get install -f  # 修复依赖问题
```

验证安装：

```bash
google-chrome --version
```

### 3. 安装 ChromeDriver

#### 方法 A：使用 webdriver-manager（推荐）

这是最简单的方法，会自动下载和管理 ChromeDriver：

```bash
pip install webdriver-manager
```

然后在代码中使用：

```python
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()))
```

#### 方法 B：手动安装 ChromeDriver

```bash
# 1. 检查 Chrome 版本
google-chrome --version

# 2. 下载对应版本的 ChromeDriver
# 访问 https://chromedriver.chromium.org/downloads
# 或使用以下命令自动下载最新版本：

# 获取 Chrome 主版本号
CHROME_VERSION=$(google-chrome --version | grep -oP '\d+\.\d+\.\d+')
CHROME_MAJOR_VERSION=$(echo $CHROME_VERSION | cut -d. -f1)

# 下载对应的 ChromeDriver
wget https://chromedriver.storage.googleapis.com/LATEST_RELEASE_${CHROME_MAJOR_VERSION} -O /tmp/chromedriver-version
CHROMEDRIVER_VERSION=$(cat /tmp/chromedriver-version)
wget https://chromedriver.storage.googleapis.com/${CHROMEDRIVER_VERSION}/chromedriver_linux64.zip

# 解压并安装
unzip chromedriver_linux64.zip
sudo mv chromedriver /usr/local/bin/
sudo chmod +x /usr/local/bin/chromedriver

# 清理
rm chromedriver_linux64.zip /tmp/chromedriver-version
```

验证安装：

```bash
chromedriver --version
```

#### 方法 C：使用包管理器（Ubuntu/Debian）

```bash
sudo apt install -y chromium-chromedriver
```

### 4. 无头模式配置（服务器环境）

如果在没有图形界面的服务器上运行，需要配置无头模式：

```python
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

chrome_options = Options()
chrome_options.add_argument("--headless")  # 无头模式
chrome_options.add_argument("--no-sandbox")  # 绕过 OS 安全模型
chrome_options.add_argument("--disable-dev-shm-usage")  # 克服资源限制

driver = webdriver.Chrome(options=chrome_options)
```

### 5. 测试安装

创建一个测试脚本验证所有组件是否正常工作：

```python
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

def test_selenium():
    chrome_options = Options()
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    
    try:
        driver = webdriver.Chrome(options=chrome_options)
        driver.get("https://www.google.com")
        print(f"页面标题: {driver.title}")
        print("✅ Selenium 配置成功！")
        driver.quit()
    except Exception as e:
        print(f"❌ 错误: {e}")

if __name__ == "__main__":
    test_selenium()
```

### 常见问题

#### 1. Chrome 版本不匹配

**错误**: `This version of ChromeDriver only supports Chrome version XX`

**解决**: 确保 ChromeDriver 版本与 Chrome 浏览器版本匹配，使用 webdriver-manager 可以自动处理。

#### 2. 权限问题

**错误**: `Permission denied`

**解决**:
```bash
sudo chmod +x /usr/local/bin/chromedriver
```

#### 3. 无法在 root 用户下运行

**错误**: `Running as root without --no-sandbox is not supported`

**解决**: 添加 `--no-sandbox` 选项到 Chrome 选项中。

#### 4. 显示相关错误

**错误**: `Could not start a new session. Response code 500`

**解决**: 在服务器环境中确保使用 `--headless` 模式。